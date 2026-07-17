import xarray as xr
import copernicusmarine
import os

# =============================================================================
# 1. CONFIGURATION GÉNÉRALE
# =============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
os.makedirs(dossier_travail, exist_ok=True)

annee_debut = 2000
annee_fin = 2024

# Zone géographique (Portugal)
lat_min, lat_max = 36.0, 44.5
lon_min, lon_max = -12.0, -8.0

# 🛠️ CORRECTION 1 : Underscore pour éviter les bugs de noms de fichiers
profondeurs = ["0_494", "250", "MLD", "400", "600"]

seasons_config = {
    "Winter": [12, 1, 2],
    "Spring": [3, 4, 5],
    "Summer": [6, 7, 8],
    "Fall":   [9, 10, 11]
}

# =============================================================================
# 2. CONNEXION (BIOGÉOCHIMIE + MLD PHYSIQUE)
# =============================================================================
print("Connexion à Copernicus Marine...")
# ID standard pour la Biogéochimie IBI (Chlorophylle)
DATASET_id_bgc = "cmems_mod_ibi_bgc-plankton_my_0.027deg_P1M-m"
DATASET_id_mld = "cmems_mod_ibi_phy-mld_my_0.027deg_P1M-m"

ds_bgc_all = copernicusmarine.open_dataset(dataset_id=DATASET_id_bgc)
ds_mld_all = copernicusmarine.open_dataset(dataset_id=DATASET_id_mld)

print("Découpage de la zone d'étude et du temps...")
# 🛠️ CORRECTION 2 : On inclut Décembre 1999 pour calculer l'hiver 2000
ds_bgc_zone = ds_bgc_all.sel(
    latitude=slice(lat_min, lat_max), 
    longitude=slice(lon_min, lon_max),
    time=slice(f"{annee_debut-1}-12-01", f"{annee_fin}-12-31")
)
ds_mld_zone = ds_mld_all.sel(
    latitude=slice(lat_min, lat_max), 
    longitude=slice(lon_min, lon_max),
    time=slice(f"{annee_debut-1}-12-01", f"{annee_fin}-12-31")
)

# =============================================================================
# 3. BOUCLE DE CALCUL
# =============================================================================
print("\n" + "="*70)
print(" DÉBUT DE LA CRÉATION DES DATASETS DE CHLOROPHYLLE")
print("="*70)

for prof in profondeurs:
    print(f"\n🚀 TRAITEMENT DE LA PROFONDEUR : {prof}")
    
    liste_datasets_saisons = []
    
    for season_name, months in seasons_config.items():
        print(f"  -> Calcul pour la saison : {season_name}...")
        liste_datasets_annees = []
        
        for year in range(annee_debut, annee_fin + 1):
            if season_name == "Winter":
                months_dates = [f"{year-1}-12-01", f"{year}-01-01", f"{year}-02-01"]
            else:
                months_dates = [f"{year}-{m:02d}-01" for m in months]
                
            try:
                # --- CAS MLD : Extraction dynamique pixel par pixel ---
                if prof == "MLD":
                    chl_mois_list = []
                    
                    for date in months_dates:
                        # Topographie de la MLD
                        mld_mois = ds_mld_zone['mlotst'].sel(time=date, method="nearest")
                        # Matrice 3D de Chlorophylle
                        chl_3d = ds_bgc_zone['chl'].sel(time=date, method="nearest")
                        
                        # 🛠️ CORRECTION 3 : Interpolation pour éviter le crash des NaN terrestres
                        chl_mld = chl_3d.interp(depth=mld_mois)
                        chl_mois_list.append(chl_mld)
                    
                    # Moyenne temporelle des 3 mois
                    chl_saison = xr.concat(chl_mois_list, dim='time').mean(dim='time')
                    
                # --- CAS DES PROFONDEURS FIXES ---
                else:
                    prof_val = 0.494 if prof == "0_494" else float(prof)
                    data_saison = ds_bgc_zone.sel(time=months_dates, depth=prof_val, method="nearest").mean(dim='time')
                    chl_saison = data_saison['chl']
                
                # Nettoyage des coordonnées parasites
                for coord in ['time', 'depth']:
                    if coord in chl_saison.coords: chl_saison = chl_saison.drop_vars(coord)
                
                # Création de la brique de l'année
                ds_annee = xr.Dataset(
                    data_vars={'mean_chl': chl_saison},
                    coords={'year': year}
                )
                liste_datasets_annees.append(ds_annee)
                
            except KeyError:
                continue
        
        if liste_datasets_annees:
            ds_saison_complete = xr.concat(liste_datasets_annees, dim='year')
            ds_saison_complete = ds_saison_complete.expand_dims(season=[season_name])
            liste_datasets_saisons.append(ds_saison_complete)
            
    if liste_datasets_saisons:
        ds_final = xr.concat(liste_datasets_saisons, dim='season')
        nom_fichier = os.path.join(dossier_travail, f"moyennes_chl_{prof}_{annee_debut}_{annee_fin}.nc")
        ds_final.to_netcdf(nom_fichier)
        print(f"✅ [SUCCÈS] Dataset sauvegardé : {nom_fichier}")

print("\n" + "="*70)
print(" TERMINÉ ! Tes 5 fichiers de chlorophylle sont prêts.")
print("="*70)
