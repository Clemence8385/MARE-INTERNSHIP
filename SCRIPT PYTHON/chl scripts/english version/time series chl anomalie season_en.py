import xarray as xr
import matplotlib.pyplot as plt
import numpy as np
import os

# ===============================================================================
# 1. GENERAL CONFIGURATION
# ===============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"

# Target point coordinates
lat_cible = 39.0
lon_cible = -11.0

annee_debut = 2000
annee_fin = 2024
annees_plot = np.arange(annee_debut, annee_fin + 1)

seasons = ["Winter", "Spring", "Summer", "Fall"]

# 🛠️ UPDATE: Only Surface, MLD and 250m
profondeurs_fichiers = ["0_494", "MLD", "250"]

# 🛠️ UPDATE: New colors (added purple for 250m)
couleurs_lignes = {
    "0_494": '#E74C3C', # Red (Surface)
    "MLD":   '#F39C12', # Orange (Mixed Layer Depth)
    "250":   '#8E44AD' # Purple (Depth: 250 m)
}

labels_prof = {
    "0_494": "Surface (0.494 m)",
    "MLD":   "Mixed Layer Depth (MLD)",
    "250":   "Depth: 250 m"
}

# ===============================================================================
# 2. TIME SERIES PLOT LOOP (Chlorophyll)
# ===============================================================================
print(f"\n=== EXTRACTION CHL ANOMALY TIME SERIES FOR POINT [Lat: {lat_cible}, Lon: {lon_cible}] ===")

var_name = "anom_chl"
prefixe_fichier = "anomalies_chl"
titre_var = "Chlorophyll-a"

for season in seasons:
    print(f"🚀 Génération du tracé pour la saison : {season}")
    plt.figure(figsize=(12, 6))
    
    # REFERENCE LINE: Dynamic Zero (Absence of anomaly)
    plt.axhline(0, color='black', linestyle='-', linewidth=1.5, alpha=0.8, zorder=1)
    
    toutes_valeurs_saison = [] # To center the Y axis at the end
    
    # --- EXTRACTION FOR EACH DEPTH ---
    for prof in profondeurs_fichiers:
        
        # 🛠️ UPDATE: Handling specific file name for 250m (with hyphen)
        if prof == "250":
            nom_fichier = os.path.join(dossier_travail, f"anomalies_chl_250_{annee_debut}_{annee_fin}.nc")
        else:
            nom_fichier = os.path.join(dossier_travail, f"{prefixe_fichier}_{prof}_{annee_debut}_{annee_fin}.nc")
        
        try:
            ds = xr.open_dataset(nom_fichier)
            
            # --------------------------------------------------------------
            # 1. MAXIMUM SECURITY: We force temporal AND spatial sorting
            # --------------------------------------------------------------
            ds = ds.sortby('latitude').sortby('longitude').sortby('year')
            
            # 2. Extraction in two stages (Season, then GPS)
            ds_saison_seule = ds[var_name].sel(season=season)
            extraction_pixel = ds_saison_seule.sel(
                latitude=lat_cible, 
                longitude=lon_cible, 
                method="nearest"
            )
            
            # --------------------------------------------------------------
            # 3. COUPLED EXTRACTION: The year and the value are welded
            # --------------------------------------------------------------
            annees_reelles = extraction_pixel['year'].values
            serie_temporelle = extraction_pixel.values
            
            # 🛠️ UPDATE: Curve plot (Smooth lines without points)
            plt.plot(annees_reelles, serie_temporelle, linewidth=2.5, 
                     color=couleurs_lignes[prof], label=labels_prof[prof], zorder=3)
            
            # Storing values ​​to calculate Y axis limits
            valeurs_propres = serie_temporelle[~np.isnan(serie_temporelle)]
            toutes_valeurs_saison.extend(valeurs_propres)
            
            ds.close()
            
        except FileNotFoundError:
            print(f"  ⚠️ Fichier introuvable : {nom_fichier}")
        except Exception as e:
            print(f"  ⚠️ Erreur lors de l'extraction de {prof}m : {e}")

    # --- SCIENTIFIC DRESSING OF THE GRAPHIC ---
    plt.title(f"{titre_var} Anomaly Time Series ({season})\nRef Climatology 2000-2024 | Point: [Lat {lat_cible}°N, Lon {abs(lon_cible)}°W]", fontsize=13, weight='bold', pad=15)
    plt.xlabel('Year', fontsize=12, weight='bold')
    plt.ylabel('Chlorophyll-a Anomaly (mg/m³)', fontsize=12, weight='bold')
    
    plt.xticks(annees_plot, rotation=45)
    plt.grid(True, linestyle='--', alpha=0.5, zorder=0)
    
    # Force the Y axis to be perfectly symmetrical around Zero (if values ​​exist)
    if toutes_valeurs_saison:
        limite_y = max(abs(np.min(toutes_valeurs_saison)), abs(np.max(toutes_valeurs_saison)))
        # We add a small margin for aesthetics (+10%)
        marge = limite_y * 0.1 if limite_y > 0 else 0.05
        plt.ylim(-limite_y - marge, limite_y + marge)
    
    plt.legend(bbox_to_anchor=(1.02, 1), loc='upper left', borderaxespad=0., fontsize=10)
    plt.tight_layout()
    
    # BACKUP
    nom_sortie = os.path.join(dossier_travail, f"TimeSeries_{var_name}_{season}_{lat_cible}_{abs(lon_cible)}.png")
    plt.savefig(nom_sortie, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   => [SUCCESS] Saved Plot: {nom_sortie}")

print("\n" + "="*60 + "\nAll Chlorophyll Anomaly Time Series have been generated successfully!")
