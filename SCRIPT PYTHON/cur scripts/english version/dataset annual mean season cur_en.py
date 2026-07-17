import xarray as xr
import copernicusmarine
import numpy as np
import os

# ===============================================================================
# 1. GENERAL CONFIGURATION AND PATHS
# ===============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
os.makedirs(dossier_travail, exist_ok=True)

annee_debut = 2000
annee_fin = 2024

# Geographic area (Portugal)
lat_min, lat_max = 36.0, 44.5
lon_min, lon_max = -12.0, -8.0

# 🛠️ FIX: Underscore to avoid Windows filename bugs
profondeurs = ["0_494", "250", "MLD", "400", "600"]

seasons_config = {
    "Winter": [12, 1, 2],
    "Spring": [3, 4, 5],
    "Summer": [6, 7, 8],
    "Fall":   [9, 10, 11]
}

# ===============================================================================
# 2. CONNECTION AND SELECTION OF THE GEOGRAPHIC AREA
# ===============================================================================
print("Connexion à Copernicus Marine...")
DATASET_id_cur = "cmems_mod_ibi_phy-cur_my_0.027deg_P1M-m"
DATASET_id_mld = "cmems_mod_ibi_phy-mld_my_0.027deg_P1M-m"

ds_cur_all = copernicusmarine.open_dataset(dataset_id=DATASET_id_cur)
ds_mld_all = copernicusmarine.open_dataset(dataset_id=DATASET_id_mld)

print("Découpage de la zone d'étude et du temps...")
# 🛠️ CORRECTION: We include December 1999 to calculate winter 2000
ds_cur_zone = ds_cur_all.sel(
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
# 3. CALCULATION LOOP (STRICT CONSERVATION OF SIGNS)
# ===============================================================================
print("\n" + "="*70)
print(" DÉBUT DE LA CRÉATION DES DATASETS DE COURANTS TOTAUX (AVEC SIGNES)")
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
                # --- SPECIAL CASE MLD: Dynamic extraction pixel by pixel ---
                if prof == "MLD":
                    uo_mois_list = []
                    vo_mois_list = []
                    
                    for date in months_dates:
                        # 1. MLD of this month (2D grid)
                        mld_mois = ds_mld_zone['mlotst'].sel(time=date, method="nearest")
                        
                        # 2. Raw 3D currents (WITH THEIR +/- SIGN)
                        uo_3d = ds_cur_zone['uo'].sel(time=date, method="nearest")
                        vo_3d = ds_cur_zone['vo'].sel(time=date, method="nearest")
                        
                        # 3. Extraction at the local MLD level
                        # 🛠️ FIX: Using .interp() to avoid crashes due to earth masks
                        uo_mld = uo_3d.interp(depth=mld_mois)
                        vo_mld = vo_3d.interp(depth=mld_mois)
                        
                        uo_mois_list.append(uo_mld)
                        vo_mois_list.append(vo_mld)
                    
                    # 4. Average of 3 months
                    uo_saison = xr.concat(uo_mois_list, dim='time').mean(dim='time')
                    vo_saison = xr.concat(vo_mois_list, dim='time').mean(dim='time')
                    
                # --- CASE OF FIXED DEPTHS ---
                else:
                    prof_val = 0.494 if prof == "0_494" else float(prof)
                    data_saison = ds_cur_zone.sel(time=months_dates, depth=prof_val, method="nearest").mean(dim='time')
                    uo_saison = data_saison['uo']
                    vo_saison = data_saison['vo']
                
                # Cleaning up coordinates for merging
                for coord in ['time', 'depth']:
                    if coord in uo_saison.coords: uo_saison = uo_saison.drop_vars(coord)
                    if coord in vo_saison.coords: vo_saison = vo_saison.drop_vars(coord)
                
                # Creation of the brick of the year
                ds_annee = xr.Dataset(
                    data_vars={
                        'total_uo': uo_saison,  # East/West current signed
                        'total_vo': vo_saison   # North/South current signed
                    },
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
        
        nom_fichier = os.path.join(dossier_travail, f"courants_totaux_{prof}_{annee_debut}_{annee_fin}.nc")
        ds_final.to_netcdf(nom_fichier)
        print(f"✅ [SUCCÈS] Fichier de courants créé : {nom_fichier}")

print("\n" + "="*70)
print(" TERMINÉ ! Tes 5 fichiers de courants sont prêts.")
print("="*70)
