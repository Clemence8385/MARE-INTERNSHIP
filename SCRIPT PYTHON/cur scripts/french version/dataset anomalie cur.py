import xarray as xr
import copernicusmarine
import numpy as np
import os

# =============================================================================
# 1. CONNEXION AUX JEUX DE DONNÉES (Courants et MLD)
# =============================================================================
DATASET_id_cur = "cmems_mod_ibi_phy-cur_my_0.027deg_P1M-m"
DATASET_id_mld = "cmems_mod_ibi_phy-mld_my_0.027deg_P1M-m"

print("Connexion à Copernicus Marine...")
ds_cur = copernicusmarine.open_dataset(dataset_id=DATASET_id_cur)
ds_mld_all = copernicusmarine.open_dataset(dataset_id=DATASET_id_mld)

# =============================================================================
# 2. DÉFINITION DES BORNES SPATIALES ET TEMPORELLES
# =============================================================================
lat_min, lat_max = 36.0, 44.5
lon_min, lon_max = -12.0, -8.0

# Découpage pur (SANS la méthode nearest ici pour éviter l'erreur)
ds_c_full = ds_cur.sel(latitude=slice(lat_min, lat_max), longitude=slice(lon_min, lon_max), time=slice("1999-12-01", "2024-12-31"))
ds_mld_full = ds_mld_all.sel(latitude=slice(lat_min, lat_max), longitude=slice(lon_min, lon_max), time=slice("1999-12-01", "2024-12-31"))

# =============================================================================
# 3. CONFIGURATION DES PROFONDEURS ET SAISONS
# =============================================================================
profondeurs_cibles = ["MLD", "0_494", "400", "600","250"]
annee_debut = 2000
annee_fin = 2024

seasons_config = {
    "Winter": [12, 1, 2],
    "Spring": [3, 4, 5],
    "Summer": [6, 7, 8],
    "Fall":   [9, 10, 11]
}

dossier_sortie = "C:/Users/33782/Documents/MARE/"
os.makedirs(dossier_sortie, exist_ok=True)

print("\n" + "="*70)
print(f" DÉBUT DE LA GÉNÉRATION DES 8 DATASETS D'ANOMALIES D'INTENSITÉ ({annee_debut}-{annee_fin})")
print("="*70)

# =============================================================================
# 4. BOUCLE PRINCIPALE SUR LES PROFONDEURS
# =============================================================================
for prof in profondeurs_cibles:
    print(f"\n🚀 TRAITEMENT DE LA PROFONDEUR : {prof}")
    
    # Si c'est une profondeur fixe, on coupe le cube 3D à cette profondeur pour accélérer
    if prof != "MLD":
        ds_c_prof = ds_c_full.sel(depth=prof, method="nearest")
        
    toutes_saisons_anom_uo = []
    toutes_saisons_anom_vo = []

    for season_name, months in seasons_config.items():
        print(f"  -> Calculs pour la saison : {season_name}...")
        
        annees_uo_liste = []
        annees_vo_liste = []

        # --- ÉTAPE A : CALCUL DES MOYENNES SAISONNIÈRES ANNÉE PAR ANNÉE ---
        for year in range(annee_debut, annee_fin + 1):
            if season_name == "Winter":
                months_dates = [f"{year-1}-12-01", f"{year}-01-01", f"{year}-02-01"]
            else:
                months_dates = [f"{year}-{m:02d}-01" for m in months]
                
            try:
                # Logique différente si on suit la MLD ou une profondeur fixe
                if prof == "MLD":
                    uo_mois_list = []
                    vo_mois_list = []
                    for date in months_dates:
                        mld_mois = ds_mld_full['mlotst'].sel(time=date, method="nearest")
                        uo_3d = ds_c_full['total_uo'].sel(time=date, method="nearest")
                        vo_3d = ds_c_full['total_vo'].sel(time=date, method="nearest")
                        
                        uo_mois_list.append(uo_3d.sel(depth=mld_mois, method="nearest"))
                        vo_mois_list.append(vo_3d.sel(depth=mld_mois, method="nearest"))
                        
                    uo_mean = xr.concat(uo_mois_list, dim='time').mean(dim='time')
                    vo_mean = xr.concat(vo_mois_list, dim='time').mean(dim='time')
                    
                else:
                    ds_saison = ds_c_prof.sel(time=months_dates, method="nearest")
                    uo_mean = ds_saison['total_uo'].mean(dim='time')
                    vo_mean = ds_saison['total_vo'].mean(dim='time')

                # On ajoute l'étiquette de l'année à la carte
                uo_mean = uo_mean.expand_dims(year=[year])
                vo_mean = vo_mean.expand_dims(year=[year])
                
                annees_uo_liste.append(uo_mean)
                annees_vo_liste.append(vo_mean)
                
            except KeyError:
                continue

        # --- ÉTAPE B : CRÉATION DE L'ANOMALIE D'INTENSITÉ PIXEL PAR PIXEL ---
        if annees_uo_liste and annees_vo_liste:
            # 1. On rassemble toutes les années de la saison
            bloc_annee_uo = xr.concat(annees_uo_liste, dim='year').load()
            bloc_annee_vo = xr.concat(annees_vo_liste, dim='year').load()

            # 2. On calcule la climatologie (la référence pure sur les 25 ans)
            clim_uo = bloc_annee_uo.mean(dim='year')
            clim_vo = bloc_annee_vo.mean(dim='year')

            # 3. LE CALCUL CRUCIAL : |Année| - |Climatologie|
            # C'est ici que l'on applique ta règle mathématique absolue
            anom_uo = np.abs(bloc_annee_uo) - np.abs(clim_uo)
            anom_vo = np.abs(bloc_annee_vo) - np.abs(clim_vo)

            # 4. On ajoute l'étiquette de la saison
            anom_uo = anom_uo.expand_dims(season=[season_name])
            anom_vo = anom_vo.expand_dims(season=[season_name])

            toutes_saisons_anom_uo.append(anom_uo)
            toutes_saisons_anom_vo.append(anom_vo)

    # =========================================================================
    # 5. ASSEMBLAGE ET SAUVEGARDE POUR CETTE PROFONDEUR (2 FICHIERS SÉPARÉS)
    # =========================================================================
    if toutes_saisons_anom_uo and toutes_saisons_anom_vo:
        print(f"  [Sauvegarde] Écriture des fichiers NetCDF pour {prof}...")
        
        # --- DATASET UO ---
        matrice_finale_uo = xr.concat(toutes_saisons_anom_uo, dim='season')
        matrice_finale_uo.name = "anom_uo"
        matrice_finale_uo.attrs["long_name"] = f"Absolute Zonal Intensity Anomaly (|U|-|Uclim|) at {prof}"
        matrice_finale_uo.attrs["units"] = "m/s (+ Stronger / - Weaker)"
        
        nom_fichier_uo = os.path.join(dossier_sortie, f"anomalies_uo_{str(prof).replace('.', '_')}_{annee_debut}_{annee_fin}.nc")
        matrice_finale_uo.to_dataset().to_netcdf(nom_fichier_uo)
        
        # --- DATASET VO ---
        matrice_finale_vo = xr.concat(toutes_saisons_anom_vo, dim='season')
        matrice_finale_vo.name = "anom_vo"
        matrice_finale_vo.attrs["long_name"] = f"Absolute Meridional Intensity Anomaly (|V|-|Vclim|) at {prof}"
        matrice_finale_vo.attrs["units"] = "m/s (+ Stronger / - Weaker)"
        
        nom_fichier_vo = os.path.join(dossier_sortie, f"anomalies_vo_{str(prof).replace('.', '_')}_{annee_debut}_{annee_fin}.nc")
        matrice_finale_vo.to_dataset().to_netcdf(nom_fichier_vo)
        
        print(f"  ✅ Fichiers créés :\n   -> {nom_fichier_uo}\n   -> {nom_fichier_vo}")

print("\n" + "="*70)
print(" SUCCÈS TOTAL : Les 8 jeux de données d'anomalies d'intensité sont prêts !")
print("="*70)
