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
profondeur_max = 400
lon_max = -11.5 # Limite au large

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
print("Connexion à Copernicus Marine (Température)...")
DATASET_id_temp = "cmems_mod_ibi_phy-temp_my_0.027deg_P1M-m"
ds_temp_brut = copernicusmarine.open_dataset(dataset_id=DATASET_id_temp)

print(f"\n=== CRÉATION DES DATASETS DE CLIMATOLOGIE DE TRANSECTS (0-{profondeur_max}m) ===")

# =============================================================================
# 3. BOUCLE DE CALCUL
# =============================================================================
for coupe in transects:
    lat_cible = coupe["lat"]
    lon_cote = coupe["lon_min"]
    
    print(f"\n🚀 Traitement du transect Lat: {lat_cible}°N...")
    nom_fichier_nc = os.path.join(dossier_travail, f"Climatology_Transect_temp_{lat_cible}N_{annee_debut}_{annee_fin}.nc")
    
    if os.path.exists(nom_fichier_nc):
        print(f"  -> Le fichier {nom_fichier_nc} existe déjà. Passage au suivant.")
        continue

    # Découpage spatial et temporel brut
    ds_coupe = ds_temp_brut.sel(latitude=lat_cible, method="nearest").sel(
        longitude=slice(lon_max, lon_cote), 
        depth=slice(0, profondeur_max), 
        time=slice(f"{annee_debut-1}-12-01", f"{annee_fin}-12-31")
    )
    
    list_climatologies_saisons = []
    
    for season_name, config in seasons_config.items():
        print(f"  -> Calcul pour la saison : {season_name}...")
        liste_annees = []
        
        for year in range(annee_debut, annee_fin + 1):
            if season_name == "Winter":
                months_dates = [f"{year-1}-12-01", f"{year}-01-01", f"{year}-02-01"]
            else:
                months_dates = [f"{year}-{m:02d}-01" for m in config["months"]]
                
            try:
                # Moyenne de la saison pour l'année Y
                temp_saison = ds_coupe['thetao'].sel(time=months_dates).mean(dim='time')
                liste_annees.append(temp_saison)
            except KeyError:
                continue
                
        # Moyenne interannuelle (Climatologie de la saison)
        clim_saison = xr.concat(liste_annees, dim='year').mean(dim='year')
        
        # On ajoute une dimension "season" pour pouvoir les ranger proprement dans le NetCDF
        clim_saison = clim_saison.expand_dims(season=[season_name])
        list_climatologies_saisons.append(clim_saison)
        
    # Fusion des 4 saisons et sauvegarde
    ds_final = xr.concat(list_climatologies_saisons, dim='season').to_dataset(name="clim_thetao")
    ds_final.to_netcdf(nom_fichier_nc)
    print(f"  ✅ Sauvegardé : {nom_fichier_nc}")

ds_temp_brut.close()
print("\n" + "="*60 + "\n✅ Succès : Tous les datasets locaux ont été générés !")
