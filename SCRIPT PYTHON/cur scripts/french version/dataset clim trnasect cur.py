import xarray as xr
import copernicusmarine
import os

# =============================================================================
# 1. CONFIGURATION
# =============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
os.makedirs(dossier_travail, exist_ok=True)

annee_debut = 2000
annee_fin = 2024
profondeur_max = 600
lon_max = -11.5 

# Tes 3 points de départ (Côte)
transects = [
    {"lat": 39.3, "lon_min": -9.36},
    {"lat": 39.0, "lon_min": -9.439},
    {"lat": 38.5, "lon_min": -9.17}
]

seasons_config = {
    "Winter": {"months": [12, 1, 2]},
    "Spring": {"months": [3, 4, 5]},
    "Summer": {"months": [6, 7, 8]},
    "Fall":   {"months": [9, 10, 11]}
}

# =============================================================================
# 2. CONNEXION COPERNICUS
# =============================================================================
print("Connexion à Copernicus Marine (Courants UO/VO)...")
DATASET_id_cur = "cmems_mod_ibi_phy-cur_my_0.027deg_P1M-m"
ds_cur_brut = copernicusmarine.open_dataset(dataset_id=DATASET_id_cur)

print(f"\n=== CRÉATION DES DATASETS DE CLIMATOLOGIE COURANTS (0-{profondeur_max}m) ===")

for coupe in transects:
    lat_cible = coupe["lat"]
    lon_cote = coupe["lon_min"]
    
    print(f"\n🚀 Traitement du transect Lat: {lat_cible}°N...")
    nom_fichier_nc = os.path.join(dossier_travail, f"Climatology_Transect_uv_{lat_cible}N_{annee_debut}_{annee_fin}.nc")
    
    if os.path.exists(nom_fichier_nc):
        print(f"  -> Le fichier {nom_fichier_nc} existe déjà. Passage au suivant.")
        continue

    # Découpage spatial et temporel brut
    ds_coupe = ds_cur_brut.sel(latitude=lat_cible, method="nearest").sel(
        longitude=slice(lon_max, lon_cote), 
        depth=slice(0, profondeur_max), 
        time=slice(f"{annee_debut-1}-12-01", f"{annee_fin}-12-31")
    )
    
    list_clim_saisons = []
    
    for season_name, config in seasons_config.items():
        print(f"  -> Calcul pour la saison : {season_name}...")
        liste_annees = []
        
        for year in range(annee_debut, annee_fin + 1):
            if season_name == "Winter":
                months_dates = [f"{year-1}-12-01", f"{year}-01-01", f"{year}-02-01"]
            else:
                months_dates = [f"{year}-{m:02d}-01" for m in config["months"]]
                
            try:
                # Moyenne de la saison pour l'année Y (UO et VO en même temps)
                cur_saison = ds_coupe[['uo', 'vo']].sel(time=months_dates).mean(dim='time')
                liste_annees.append(cur_saison)
            except KeyError:
                continue
                
        # Climatologie de la saison sur 25 ans
        clim_saison = xr.concat(liste_annees, dim='year').mean(dim='year')
        clim_saison = clim_saison.expand_dims(season=[season_name])
        list_clim_saisons.append(clim_saison)
        
    # Sauvegarde
    ds_final = xr.concat(list_clim_saisons, dim='season')
    ds_final = ds_final.rename({'uo': 'clim_uo', 'vo': 'clim_vo'})
    ds_final.to_netcdf(nom_fichier_nc)
    print(f"  ✅ Sauvegardé : {nom_fichier_nc}")

ds_cur_brut.close()
print("\n" + "="*60 + "\n✅ Succès : Tous les datasets courants locaux ont été générés !")
