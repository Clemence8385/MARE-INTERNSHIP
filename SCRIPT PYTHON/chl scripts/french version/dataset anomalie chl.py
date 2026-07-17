import xarray as xr
import os

# =============================================================================
# 1. CONFIGURATION GÉNÉRALE
# =============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/"
profondeurs = ["0_494", "MLD","250", "400", "600"]
annee_debut = 2000
annee_fin = 2024

print("\n" + "="*70)
print(f" DÉBUT DE LA GÉNÉRATION DES DATASETS D'ANOMALIES CHL ({annee_debut}-{annee_fin})")
print("="*70)

# =============================================================================
# 2. BOUCLE DE CALCUL MATHÉMATIQUE SUR FICHIERS LOCAUX
# =============================================================================
for prof in profondeurs:
    print(f"\n🚀 TRAITEMENT DE LA PROFONDEUR : {prof}")
    
    # 1. Fichiers d'entrée (Les totaux) et de sortie (Les anomalies)
    nom_fichier_in = os.path.join(dossier_travail, f"moyennes_chl_{prof}_{annee_debut}_{annee_fin}.nc")
    nom_fichier_out = os.path.join(dossier_travail, f"anomalies_chl_{prof}_{annee_debut}_{annee_fin}.nc")
    
    if not os.path.exists(nom_fichier_in):
        print(f"  ⚠️ Fichier introuvable : {nom_fichier_in}. Calcul ignoré.")
        continue
        
    # Ouverture du bloc de données local
    ds_total = xr.open_dataset(nom_fichier_in)
    
    print("  -> Calcul de la climatologie de référence (25 ans)...")
    # Équivalent de ton "ÉTAPE B - point 2" : Moyenne de référence sur l'axe des années
    clim_chl = ds_total['mean_chl'].mean(dim='year')
    
    print("  -> Soustraction pixel par pixel (Année - Climatologie)...")
    # Équivalent de ton "ÉTAPE B - point 3" : La magie de xarray aligne automatiquement les pixels
    anom_chl = ds_total['mean_chl'] - clim_chl
    
    # =========================================================================
    # 3. ASSEMBLAGE ET SAUVEGARDE DU NOUVEAU DATASET
    # =========================================================================
    print("  [Sauvegarde] Écriture du fichier NetCDF d'anomalies...")
    ds_anom = xr.Dataset(
        data_vars={'anom_chl': anom_chl},
        coords=ds_total.coords # On conserve strictement tes étiquettes GPS et temporelles !
    )
    
    # Ajout des métadonnées scientifiques
    ds_anom['anom_chl'].attrs["long_name"] = f"Chlorophyll-a Anomaly at {prof}"
    ds_anom['anom_chl'].attrs["units"] = "mg/m³ (+ Bloom exceptionnel / - Déficit)"
    
    ds_anom.to_netcdf(nom_fichier_out)
    ds_total.close()
    
    print(f"  ✅ Fichier créé : anomalies_chl_{prof}_{annee_debut}_{annee_fin}.nc")

print("\n" + "="*70)
print(" SUCCÈS TOTAL : Tes 4 jeux de données d'anomalies CHL sont prêts sur ton PC !")
print("="*70)
ds_test = xr.open_dataset(nom_fichier_out)

ds_test.close()
