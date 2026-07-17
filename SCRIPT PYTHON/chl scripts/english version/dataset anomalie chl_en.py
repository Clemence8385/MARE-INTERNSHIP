import xarray as xr
import os

# ===============================================================================
# 1. GENERAL CONFIGURATION
# ===============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/"
profondeurs = ["0_494", "MLD","250", "400", "600"]
annee_debut = 2000
annee_fin = 2024

print("\n" + "="*70)
print(f" DÉBUT DE LA GÉNÉRATION DES DATASETS D'ANOMALIES CHL ({annee_debut}-{annee_fin})")
print("="*70)

# ===============================================================================
# 2. MATHEMATICAL CALCULATION LOOP ON LOCAL FILES
# ===============================================================================
for prof in profondeurs:
    print(f"\n🚀 TRAITEMENT DE LA PROFONDEUR : {prof}")
    
    # 1. Input files (Totals) and output files (Anomalies)
    nom_fichier_in = os.path.join(dossier_travail, f"moyennes_chl_{prof}_{annee_debut}_{annee_fin}.nc")
    nom_fichier_out = os.path.join(dossier_travail, f"anomalies_chl_{prof}_{annee_debut}_{annee_fin}.nc")
    
    if not os.path.exists(nom_fichier_in):
        print(f"  ⚠️ Fichier introuvable : {nom_fichier_in}. Calcul ignoré.")
        continue
        
    # Opening the local data block
    ds_total = xr.open_dataset(nom_fichier_in)
    
    print("  -> Calcul de la climatologie de référence (25 ans)...")
    # Equivalent to your "STEP B - point 2": Reference average on the year axis
    clim_chl = ds_total['mean_chl'].mean(dim='year')
    
    print("  -> Soustraction pixel par pixel (Année - Climatologie)...")
    # Equivalent to your "STEP B - point 3": The magic of xarray automatically aligns the pixels
    anom_chl = ds_total['mean_chl'] - clim_chl
    
    # ===============================================================================
    # 3. ASSEMBLY AND SAVING THE NEW DATASET
    # ===============================================================================
    print("  [Sauvegarde] Écriture du fichier NetCDF d'anomalies...")
    ds_anom = xr.Dataset(
        data_vars={'anom_chl': anom_chl},
        coords=ds_total.coords # We strictly keep your GPS and time tags!
    )
    
    # Addition of scientific metadata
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
