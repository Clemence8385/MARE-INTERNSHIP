import xarray as xr
import copernicusmarine
import os

# ===============================================================================
# 1. TRANSECT AND TIME SETUP
# ===============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
os.makedirs(dossier_travail, exist_ok=True)

annee_debut = 2000
annee_fin = 2024
profondeur_max = 400  # Limit requested at 400m
lon_max = -11.5       # Offshore limit

# Configuring your 3 specific contact details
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

# ===============================================================================
# 2. COPERNICUS CONNECTION (BGC DATASET)
# ===============================================================================
print("Connexion à Copernicus Marine (Chlorophylle)...")
DATASET_id_chl = "cmems_mod_ibi_bgc-plankton_my_0.027deg_P1M-m"
ds_chl_brut = copernicusmarine.open_dataset(dataset_id=DATASET_id_chl)

print(f"\n=== CRÉATION DES DATASETS NETCDF (CHL 0-{profondeur_max}m) ===")

# ===============================================================================
# 3. INTERANNUAL CALCULATION LOOP
# ===============================================================================
for coupe in transects:
    lat_cible = coupe["lat"]
    lon_cote = coupe["lon_min"]
    
    print(f"\n🚀 Calcul de la climatologie pour le transect Lat: {lat_cible}°N...")
    nom_fichier_nc = os.path.join(dossier_travail, f"Climatology_Transect_chl_{lat_cible}N_{annee_debut}_{annee_fin}.nc")
    
    if os.path.exists(nom_fichier_nc):
        print(f"  -> Le fichier {nom_fichier_nc} existe déjà. Passage au suivant.")
        continue

    # Wide spatial and temporal division (includes December 1999 for winter 2000)
    ds_coupe = ds_chl_brut.sel(latitude=lat_cible, method="nearest").sel(
        longitude=slice(lon_max, lon_cote), 
        depth=slice(0, profondeur_max), 
        time=slice(f"{annee_debut-1}-12-01", f"{annee_fin}-12-31")
    )
    
    list_climatologies_saisons = []
    
    for season_name, config in seasons_config.items():
        print(f"  -> Traitement saisonnier : {season_name}...")
        liste_annees = []
        
        for year in range(annee_debut, annee_fin + 1):
            if season_name == "Winter":
                months_dates = [f"{year-1}-12-01", f"{year}-01-01", f"{year}-02-01"]
            else:
                months_dates = [f"{year}-{m:02d}-01" for m in config["months"]]
                
            try:
                # Season average for the annual block pixel by pixel
                chl_saison = ds_coupe['chl'].sel(time=months_dates).mean(dim='time')
                liste_annees.append(chl_saison)
            except KeyError:
                continue
                
        # Final interannual average over 25 years
        clim_saison = xr.concat(liste_annees, dim='year').mean(dim='year')
        
        # Organization of the seasonal dimension for own storage
        clim_saison = clim_saison.expand_dims(season=[season_name])
        list_climatologies_saisons.append(clim_saison)
        
    # Final structuring of the local NetCDF file
    ds_final = xr.concat(list_climatologies_saisons, dim='season').to_dataset(name="clim_chl")
    ds_final.to_netcdf(nom_fichier_nc)
    print(f"  ✅ Fichier généré avec succès : {nom_fichier_nc}")

ds_chl_brut.close()
print("\n" + "="*60 + "\n✅ Succès : Tous les sous-jeux de données locaux sont prêts !")
