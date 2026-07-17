import xarray as xr
import copernicusmarine
import os

# ===============================================================================
# 1. GENERAL CONFIGURATION
# ===============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
os.makedirs(dossier_travail, exist_ok=True)

annee_debut = 2000
annee_fin = 2024

# Geographic area (Portugal)
lat_min, lat_max = 36.0, 44.5
lon_min, lon_max = -12.0, -8.0

# 🛠️ CORRECTION: Added commas and underscore for surface (file security)
profondeurs = ["0_494", "250", "MLD", "400", "600"]

seasons_config = {
    "Winter": [12, 1, 2],
    "Spring": [3, 4, 5],
    "Summer": [6, 7, 8],
    "Fall":   [9, 10, 11]
}

# ===============================================================================
# 2. CONNECTION (PHYSICAL TEMPERATURE + PHYSICAL MLD)
# ===============================================================================
print("Connexion à Copernicus Marine...")
# Standard ID for IBI Physics (Temperature)
DATASET_id_phy = "cmems_mod_ibi_phy-temp_my_0.027deg_P1M-m"
DATASET_id_mld = "cmems_mod_ibi_phy-mld_my_0.027deg_P1M-m"

ds_phy_all = copernicusmarine.open_dataset(dataset_id=DATASET_id_phy)
ds_mld_all = copernicusmarine.open_dataset(dataset_id=DATASET_id_mld)

print("Découpage de la zone d'étude et du temps...")
# 🛠️ CORRECTION: We include December 1999 to be able to calculate winter 2000!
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

# ===============================================================================
# 3. COMPUTATION LOOP
# ===============================================================================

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
                # --- MLD CASE: Dynamic extraction pixel by pixel ---
                if prof == "MLD":
                    temp_mois_list = []
                    
                    for date in months_dates:
                        # Topography of the MLD
                        mld_mois = ds_mld_zone['mlotst'].sel(time=date, method="nearest")
                        # 3D Temperature Matrix
                        temp_3d = ds_phy_zone['thetao'].sel(time=date, method="nearest")
                        
                        # Monitoring of the relief of the MLD
                        temp_mld = temp_3d.sel(depth=mld_mois, method="nearest")
                        temp_mois_list.append(temp_mld)
                    
                    # Time average of 3 months
                    temp_saison = xr.concat(temp_mois_list, dim='time').mean(dim='time')
                    
                # --- CASE OF FIXED DEPTHS ---
                else:
                    prof_val = 0.494 if prof == "0_494" else float(prof)
                    data_saison = ds_phy_zone.sel(time=months_dates, depth=prof_val, method="nearest").mean(dim='time')
                    temp_saison = data_saison['thetao']
                
                # Cleaning up spurious coordinates
                for coord in ['time', 'depth']:
                    if coord in temp_saison.coords: temp_saison = temp_saison.drop_vars(coord)
                
                # Creation of the brick of the year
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
