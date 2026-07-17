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

# 🛠️ CORRECTION : Virgules ajoutées et underscore pour la surface (sécurité fichier)
profondeurs = ["0_494", "250", "MLD", "400", "600"]

seasons_config = {
    "Winter": [12, 1, 2],
    "Spring": [3, 4, 5],
    "Summer": [6, 7, 8],
    "Fall":   [9, 10, 11]
}

# =============================================================================
# 2. CONNEXION (TEMPÉRATURE PHYSIQUE + MLD PHYSIQUE)
# =============================================================================
print("Connexion à Copernicus Marine...")
# ID standard pour la Physique IBI (Température)
DATASET_id_phy = "cmems_mod_ibi_phy-temp_my_0.027deg_P1M-m"
DATASET_id_mld = "cmems_mod_ibi_phy-mld_my_0.027deg_P1M-m"

ds_phy_all = copernicusmarine.open_dataset(dataset_id=DATASET_id_phy)
ds_mld_all = copernicusmarine.open_dataset(dataset_id=DATASET_id_mld)

print("Découpage de la zone d'étude et du temps...")
# 🛠️ CORRECTION : On inclut Décembre 1999 pour pouvoir calculer l'hiver 2000 !
ds_phy_zone = ds_phy_all.sel(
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
                    temp_mois_list = []
                    
                    for date in months_dates:
                        # Topographie de la MLD
                        mld_mois = ds_mld_zone['mlotst'].sel(time=date, method="nearest")
                        # Matrice 3D de Température
                        temp_3d = ds_phy_zone['thetao'].sel(time=date, method="nearest")
                        
                        # Suivi du relief de la MLD
                        temp_mld = temp_3d.sel(depth=mld_mois, method="nearest")
                        temp_mois_list.append(temp_mld)
                    
                    # Moyenne temporelle des 3 mois
                    temp_saison = xr.concat(temp_mois_list, dim='time').mean(dim='time')
                    
                # --- CAS DES PROFONDEURS FIXES ---
                else:
                    prof_val = 0.494 if prof == "0_494" else float(prof)
                    data_saison = ds_phy_zone.sel(time=months_dates, depth=prof_val, method="nearest").mean(dim='time')
                    temp_saison = data_saison['thetao']
                
                # Nettoyage des coordonnées parasites
                for coord in ['time', 'depth']:
                    if coord in temp_saison.coords: temp_saison = temp_saison.drop_vars(coord)
                
                # Création de la brique de l'année
                ds_annee = xr.Dataset(
                    data_vars={'mean_thetao': temp_saison},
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
        nom_fichier = os.path.join(dossier_travail, f"moyennes_temp_{prof}_{annee_debut}_{annee_fin}.nc")
        ds_final.to_netcdf(nom_fichier)
        print(f"✅ [SUCCÈS] Dataset sauvegardé : {nom_fichier}")

print("\n" + "="*70)
print(" TERMINÉ ! Tes 5 fichiers de TEMPÉRATURE sont prêts.")
print("="*70)
