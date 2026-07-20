import xarray as xr
import matplotlib.pyplot as plt
import numpy as np
import os

# ===============================================================================
# 1. GENERAL CONFIGURATION
# ===============================================================================
# Make sure this folder points to where you generated the NetCDF files
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"

# Target point coordinates (Deep ocean point)
lat_cible = 39.0
lon_cible = -10.5

annee_debut = 2000
annee_fin = 2024
annees_plot = np.arange(annee_debut, annee_fin + 1)

seasons = ["Winter", "Spring", "Summer", "Fall"]

# Aesthetics of curves (Colors dedicated to seasons)
couleurs_saisons = {
    "Winter": '#2980B9', # Blue (Winter)
    "Spring": '#27AE60', # Green (Spring)
    "Summer": '#E74C3C', # Red (Summer)
    "Fall":   '#F39C12'  # Orange (Fall)
}

# Fixed depth for this analysis
prof_cible = "250"

# Variables to process
variables_a_traiter = [
    ("anom_uo", "anomalies_uo", "Absolute Zonal Intensity Anomaly (|U|-|Uclim|)"),
    ("anom_vo", "anomalies_vo", "Absolute Meridional Intensity Anomaly (|V|-|Vclim|)")
]

# ===============================================================================
# 2. TIME SERIES PLOT (1 Graph per variable, 4 Seasons)
# ===============================================================================
print(f"\n=== EXTRACTION INTENSITY ANOMALY TIME SERIES FOR POINT [Lat: {lat_cible}, Lon: {lon_cible}] AT {prof_cible}m ===")

for var_name, prefixe_fichier, titre_var in variables_a_traiter:
    print(f"\n🚀 Processing variable: {titre_var}")
    
    # Create one figure per variable
    plt.figure(figsize=(12, 6))
    
    # REFERENCE LINE: Dynamic Zero (Normal Intensity)
    plt.axhline(0, color='black', linestyle='-', linewidth=1.5, alpha=0.8, zorder=1)
    
    toutes_valeurs = [] # To center the Y axis dynamically
    
    # Target file for 250m
    nom_fichier = os.path.join(dossier_travail, f"{prefixe_fichier}_{prof_cible}_{annee_debut}_{annee_fin}.nc")
    
    try:
        ds = xr.open_dataset(nom_fichier)
        
        # --------------------------------------------------------------
        # 1. MAXIMUM SECURITY: We force temporal AND spatial sorting
        # --------------------------------------------------------------
        ds = ds.sortby('latitude').sortby('longitude').sortby('year')
        
        # --- LOOP OVER SEASONS TO PLOT CURVES ---
        for season in seasons:
            # 2. Extraction in two stages (Season, then GPS)
            ds_saison = ds[var_name].sel(season=season)
            extraction_pixel = ds_saison.sel(
                latitude=lat_cible, 
                longitude=lon_cible, 
                method="nearest"
            )
            
            # 3. Coupled extraction
            annees_reelles = extraction_pixel['year'].values
            serie_temporelle = extraction_pixel.values
            
            # Curve plot (Smooth lines, season colors)
            plt.plot(annees_reelles, serie_temporelle, linewidth=2, 
                     color=couleurs_saisons[season], label=season, zorder=3)
            
            # Storing values to calculate Y axis limits
            valeurs_propres = serie_temporelle[~np.isnan(serie_temporelle)]
            toutes_valeurs.extend(valeurs_propres)
            
        ds.close()
        
    except FileNotFoundError:
        print(f"  ⚠️ File not found: {nom_fichier}")
    except Exception as e:
        print(f"  ⚠️ Error during extraction: {e}")

    # --- SCIENTIFIC DRESSING OF THE GRAPHIC ---
    titre_complet = f"Seasonal {titre_var} at {prof_cible}m\nRef Climatology 2000-2024 | Point: [Lat {lat_cible}°N, Lon {abs(lon_cible)}°W]\n(+ Values = Stronger Current | - Values = Weaker Current)"
    plt.title(titre_complet, fontsize=12, weight='bold', pad=15)
    
    plt.xlabel('Year', fontsize=12, weight='bold')
    plt.ylabel('Intensity Anomaly (m/s)', fontsize=12, weight='bold')
    
    plt.xticks(annees_plot, rotation=45)
    plt.grid(True, linestyle='--', alpha=0.5, zorder=0)
    
    # Force the Y axis to be perfectly symmetrical around Zero
    if toutes_valeurs:
        limite_y = max(abs(np.min(toutes_valeurs)), abs(np.max(toutes_valeurs)))
        plt.ylim(-limite_y - 0.02, limite_y + 0.02)
    
    plt.legend(title="Seasons", bbox_to_anchor=(1.02, 1), loc='upper left', borderaxespad=0., fontsize=10)
    plt.tight_layout()
    
    # BACKUP
    nom_sortie = os.path.join(dossier_travail, f"TimeSeries_Saisons_Intensity_{var_name}_{prof_cible}m_{lat_cible}_{abs(lon_cible)}.png")
    plt.savefig(nom_sortie, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   => [SUCCESS] Saved Plot: {nom_sortie}")

print("\n" + "="*60 + "\nAll Intensity Anomaly Time Series have been generated successfully!")
