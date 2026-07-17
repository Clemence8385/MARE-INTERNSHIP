import xarray as xr
import matplotlib.pyplot as plt
import numpy as np
import os

# ===============================================================================
# 1. GENERAL CONFIGURATION
# ===============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"

# Target point coordinates
lat_cible = 41.0
lon_cible = -11.0

annee_debut = 2000
annee_fin = 2024

profondeurs = ["0_494", "MLD", "250", "400", "600"]
seasons = ["Winter", "Spring", "Summer", "Fall"]

# Aesthetics of curves (same as currents for uniformity)
couleurs = {
    "0_494": '#E74C3C', # Red (Surface)
    "MLD":   '#F39C12', # Orange (Mixed Layer Depth)
    "250":   '#8E44AD', # Purple (Depth: 250 m)
    "400":   '#1ABC9C', # Blue-Green (Intermediate depth)
    "600":   '#2980B9' # Dark Blue (Deep Ocean)
}

labels = {
    "0_494": "Surface (0.494 m)",
    "MLD":   "Mixed Layer Depth (MLD)",
    "250":   "Depth: 250 m",
    "400":   "Depth: 400 m",
    "600":   "Depth: 600 m"
}


# Single variable for chlorophyll
var_name = "mean_thetao"
titre_var = "Temperature"

# ===============================================================================
# 2. GRAPH PLOTTING LOOP (Total Averages)
# ===============================================================================

for season in seasons:
    print(f"\n🚀 Génération du tracé pour la saison : {season}")
    plt.figure(figsize=(12, 6))
    
    # The famous Zero line (useful here to show the chlorophyll floor)
    plt.axhline(0, color='black', linestyle='-', linewidth=1.5, alpha=0.8, zorder=1)
    
    toutes_valeurs_saison = []
    
    # --- READING AND EXTRACTION INTO YOUR LOCAL AVERAGE FILES ---
    for prof in profondeurs:
        # We will look for the raw files generated at the very beginning
        nom_fichier = os.path.join(dossier_travail, f"moyennes_temp_{prof}_{annee_debut}_{annee_fin}.nc")
        
        try:
            ds = xr.open_dataset(nom_fichier)
            
            # 1. ABSOLUTE SECURITY: We lock geographic and temporal sorting
            ds = ds.sortby('latitude').sortby('longitude').sortby('year')
            
            # 2. EXTRACTION IN 2 STEPS (Season first, then GPS point)
            ds_saison = ds[var_name].sel(season=season)
            extraction_pixel = ds_saison.sel(
                latitude=lat_cible, 
                longitude=lon_cible, 
                method="nearest"
            )
            
            # 3. RECOVERY OF YEARS AND WELDED VALUES
            annees_reelles = extraction_pixel['year'].values
            valeurs_temp = extraction_pixel.values
            
            # Trace
            plt.plot(annees_reelles, valeurs_temp, linewidth=2, 
                     color=couleurs[prof], label=labels[prof], zorder=3)
            
            # Storage for Y axis calibration
            valeurs_propres = valeurs_temp[~np.isnan(valeurs_temp)]
            toutes_valeurs_saison.extend(valeurs_propres)
            
            ds.close()
            
        except FileNotFoundError:
            print(f"  ⚠️ Fichier introuvable : moyennes_temp_{prof}_{annee_debut}_{annee_fin}.nc")
        except Exception as e:
            print(f"  ⚠️ Erreur inattendue pour {prof}m : {e}")

    # --- GRAPHIC DRESSING ---
    plt.title(f"Time Series of Seasonal Mean {titre_var}\nSeason: {season} | Point: [Lat {lat_cible}°N, Lon {abs(lon_cible)}°W]", fontsize=13, weight='bold', pad=15)
    plt.xlabel('Year', fontsize=12, weight='bold')
    # Corrected unit: we move to concentration
    plt.ylabel('Temperature (°C)', fontsize=12, weight='bold')
    
    plt.xticks(np.arange(annee_debut, annee_fin + 1), rotation=45)
    plt.grid(True, linestyle='--', alpha=0.5, zorder=0)
    
    # Y-axis dynamic calibration
    if toutes_valeurs_saison:
        max_y = np.max(toutes_valeurs_saison)
        marge = max_y * 0.1 if max_y > 0 else 0.1
        # The Y scale starts a bit below 0 to clearly see the baseline, and goes up to the maximum + margin
        plt.ylim(10, max_y + marge)
    
    plt.legend(bbox_to_anchor=(1.02, 1), loc='upper left', borderaxespad=0., fontsize=10)
    plt.tight_layout()
    
    # Backup (The name contains "Total" to differentiate them from anomalies)
    nom_sortie = os.path.join(dossier_travail, f"TimeSeries_Total_temp_{season}_{lat_cible}_{abs(lon_cible)}.png")
    plt.savefig(nom_sortie, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   => ✅ Graphique sauvegardé : TimeSeries_Total_temp_{season}_{lat_cible}_{abs(lon_cible)}.png")


