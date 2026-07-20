import xarray as xr
import matplotlib.pyplot as plt
import numpy as np
import os

# ===============================================================================
# 1. GENERAL CONFIGURATION
# ===============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"

# Target point coordinates (Shifted offshore to ensure >250m depth)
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

# Variable configuration
var_name = "mean_thetao"
prefixe_fichier = "moyennes_temp"
titre_var = "Temperature"
prof_cible = "250"

# ===============================================================================
# 2. TIME SERIES PLOT (1 Graph, 4 Seasons)
# ===============================================================================

print(f"🚀 Generating plot at {prof_cible}m for point: [Lat {lat_cible}°N, Lon {abs(lon_cible)}°W]")

# Creation of a single figure for all seasons
plt.figure(figsize=(12, 6))

toutes_valeurs = [] # To calibrate the Y axis at the end

# Define the file name once for the 250m depth
nom_fichier = os.path.join(dossier_travail, f"{prefixe_fichier}_{prof_cible}_{annee_debut}_{annee_fin}.nc")

try:
    # Open the dataset
    ds = xr.open_dataset(nom_fichier)
    
    # --------------------------------------------------------------
    # 1. MAXIMUM SECURITY: We force temporal AND spatial sorting
    # --------------------------------------------------------------
    ds = ds.sortby('latitude').sortby('longitude').sortby('year')
    
    # --- LOOP OVER SEASONS ---
    for season in seasons:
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
        
        # Curve plot (Smooth lines, no markers)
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
titre_complet = f"Seasonal Mean {titre_var} at {prof_cible}m\nYears {annee_debut}-{annee_fin} | Point: [Lat {lat_cible}°N, Lon {abs(lon_cible)}°W]"
plt.title(titre_complet, fontsize=13, weight='bold', pad=15)

plt.xlabel('Year', fontsize=12, weight='bold')
plt.ylabel('Temperature (°C)', fontsize=12, weight='bold')

plt.xticks(annees_plot, rotation=45)
plt.grid(True, linestyle='--', alpha=0.5, zorder=0)

# Dynamic Y-axis calibration for absolute values (Min to Max with margins)
if toutes_valeurs:
    min_y = np.min(toutes_valeurs)
    max_y = np.max(toutes_valeurs)
    # Add a proportional margin (+/- 10% of the value range)
    marge = (max_y - min_y) * 0.1 if max_y > min_y else 0.5
    plt.ylim(min_y - marge, max_y + marge)

plt.legend(title="Seasons", bbox_to_anchor=(1.02, 1), loc='upper left', borderaxespad=0., fontsize=10)
plt.tight_layout()

# BACKUP
nom_sortie = os.path.join(dossier_travail, f"TimeSeries_Saisons_Total_temp_{prof_cible}m_{lat_cible}_{abs(lon_cible)}.png")
plt.savefig(nom_sortie, dpi=300, bbox_inches='tight')
plt.close()

print(f"   => [SUCCESS] Saved Plot: {nom_sortie}")
