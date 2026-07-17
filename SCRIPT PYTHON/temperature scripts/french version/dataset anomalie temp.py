import xarray as xr
import os

# =============================================================================
# 1. CONFIGURATION GÉNÉRALE
# =============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
profondeurs = ["0_494", "MLD", "250", "400", "600"]
annee_debut = 2000
annee_fin = 2024


# =============================================================================
# 2. BOUCLE DE CALCUL MATHÉMATIQUE SUR FICHIERS LOCAUX
# =============================================================================
for prof in profondeurs:
    print(f"\n🚀 TRAITEMENT DE LA PROFONDEUR : {prof}")
    
    # 1. Fichiers d'entrée (Les totaux) et de sortie (Les anomalies)
    nom_fichier_in = os.path.join(dossier_travail, f"moyennes_temp_{prof}_{annee_debut}_{annee_fin}.nc")
    nom_fichier_out = os.path.join(dossier_travail, f"anomalies_temp_{prof}_{annee_debut}_{annee_fin}.nc")
    
    if not os.path.exists(nom_fichier_in):
        print(f"  ⚠️ Fichier introuvable : {nom_fichier_in}. Calcul ignoré.")
        continue
        
    # Ouverture du bloc de données local
    ds_total = xr.open_dataset(nom_fichier_in)
    
    print("  -> Calcul de la climatologie de référence (25 ans)...")
    # Équivalent de ton "ÉTAPE B - point 2" : Moyenne de référence sur l'axe des années
    clim_temp = ds_total['mean_thetao'].mean(dim='year')
    
    print("  -> Soustraction pixel par pixel (Année - Climatologie)...")
    # Équivalent de ton "ÉTAPE B - point 3" : La magie de xarray aligne automatiquement les pixels
    anom_temp = ds_total['mean_thetao'] - clim_temp
    
    # =========================================================================
    # 3. ASSEMBLAGE ET SAUVEGARDE DU NOUVEAU DATASET
    # =========================================================================
    ds_anom = xr.Dataset(
        data_vars={'anom_temp': anom_temp},
        coords=ds_total.coords # On conserve strictement tes étiquettes GPS et temporelles !
    )
    
    # Ajout des métadonnées scientifiques
    ds_anom['anom_temp'].attrs["long_name"] = f"Temperature Anomaly at {prof}"
    ds_anom['anom_temp'].attrs["units"] = "°C "
    
    ds_anom.to_netcdf(nom_fichier_out)
    ds_total.close()
    
    print(f"  ✅ Fichier créé : anomalies_temp_{prof}_{annee_debut}_{annee_fin}.nc")

print("\n" + "="*70)
print(" SUCCÈS TOTAL : Tes 5 jeux de données d'anomalies CHL sont prêts sur ton PC !")
print("="*70)
ds_test = xr.open_dataset(nom_fichier_out)

ds_test.close()

