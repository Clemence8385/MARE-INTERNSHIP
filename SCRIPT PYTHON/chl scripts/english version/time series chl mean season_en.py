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

profondeurs = ["0_494", "MLD", "250"]
seasons = ["Winter", "Spring", "Summer", "Fall"]

# Aesthetics of curves
couleurs = {
    "0_494": '#E74C3C', # Red (Surface)
    "MLD":   '#F39C12', # Orange (Mixed Layer Depth)
    "250":   '#8E44AD' # Purple (Depth: 250 m)
}

labels = {
    "0_494": "Surface (0.494 m)",
    "MLD":   "Mixed Layer Depth (MLD)",
    "250":   "Depth: 250 m"
}

titre_var = "Chlorophyll-a Concentration"

# ===============================================================================
# 2. GRAPH PLOTTING LOOP (Total Averages)
# ===============================================================================
print(f"\n=== TRACÉ DES TIME SERIES TOTALES CHL POUR [Lat: {lat_cible}, Lon: {lon_cible}] ===")

for season in seasons:
    print(f"\n🚀 Génération du tracé pour la saison : {season}")
    plt.figure(figsize=(12, 6))
    
    # The Zero line to show the absolute floor
    plt.axhline(0, color='black', linestyle='-', linewidth=1.5, alpha=0.8, zorder=1)
    
    toutes_valeurs_saison = []
    
    # --- READING AND EXTRACTION INTO YOUR LOCAL AVERAGE FILES ---
    for prof in profondeurs:
        nom_fichier = os.path.join(dossier_travail, f"moyennes_chl_{prof}_{annee_debut}_{annee_fin}.nc")
        var_name_actuel = "mean_chl" # The classic name of other files
        
        try:
            ds = xr.open_dataset(nom_fichier)
            
            # 1. ABSOLUTE SECURITY: We lock geographic and temporal sorting
            ds = ds.sortby('latitude').sortby('longitude').sortby('year')
            
            # 2. TWO-STEP EXTRACTION with the right variable
            ds_saison = ds[var_name_actuel].sel(season=season)
            extraction_pixel = ds_saison.sel(
                latitude=lat_cible, 
                longitude=lon_cible, 
                method="nearest"
            )
            
            # 3. RECOVERY OF YEARS AND WELDED VALUES
            annees_reelles = extraction_pixel['year'].values
            valeurs_chl = extraction_pixel.values
            
            # Strict continuous line plot
            plt.plot(annees_reelles, valeurs_chl, linewidth=2.5, 
                     color=couleurs[prof], label=labels[prof], zorder=3)
            
            # Storage for Y axis calibration
            valeurs_propres = valeurs_chl[~np.isnan(valeurs_chl)]
            toutes_valeurs_saison.extend(valeurs_propres)
            
            ds.close()
            
        except FileNotFoundError:
            print(f"  ⚠️ Fichier introuvable : {nom_fichier}")
        except Exception as e:
            print(f"  ⚠️ Erreur inattendue pour {prof}m : {e}")

    # --- GRAPHIC DRESSING ---
    plt.title(f"Time Series of Seasonal Mean {titre_var}\nSeason: {season} | Point: [Lat {lat_cible}°N, Lon {abs(lon_cible)}°W]", fontsize=13, weight='bold', pad=15)
    plt.xlabel('Year', fontsize=12, weight='bold')
    plt.ylabel('Chlorophyll-a (mg/m³)', fontsize=12, weight='bold')
    
    plt.xticks(np.arange(annee_debut, annee_fin + 1), rotation=45)
    plt.grid(True, linestyle='--', alpha=0.5, zorder=0)
    
    # Y-axis dynamic calibration
    if toutes_valeurs_saison:
        max_y = np.max(toutes_valeurs_saison)
        marge = max_y * 0.1 if max_y > 0 else 0.1
        plt.ylim(-0.02, max_y + marge) # Starts a bit below 0 for aesthetics
    
    plt.legend(bbox_to_anchor=(1.02, 1), loc='upper left', borderaxespad=0., fontsize=10)
    plt.tight_layout()
    
    # Backup
    nom_sortie = os.path.join(dossier_travail, f"TimeSeries_Total_CHL_{season}_{lat_cible}_{abs(lon_cible)}.png")
    plt.savefig(nom_sortie, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   => ✅ Graphique sauvegardé : TimeSeries_Total_CHL_{season}_{lat_cible}_{abs(lon_cible)}.png")

print("\n" + "="*60 + "\n✅ Succès : Tes 4 graphiques de moyennes totales CHL sont prêts et parfaitement calibrés !")
