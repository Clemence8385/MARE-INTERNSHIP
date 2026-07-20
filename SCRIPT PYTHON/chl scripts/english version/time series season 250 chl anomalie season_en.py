import xarray as xr
import matplotlib.pyplot as plt
import numpy as np
import os

# ===============================================================================
# 1. GENERAL CONFIGURATION
# ===============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"

# Target point coordinates (Deep ocean point to avoid land/shelf masking)
lat_cible, lon_cible = 39.0, -10.5
annee_debut, annee_fin = 2000, 2024
annees_plot = np.arange(annee_debut, annee_fin + 1)

# Fixed depth for this analysis
prof_cible = "250"
seasons = ["Winter", "Spring", "Summer", "Fall"]

# Aesthetics of curves (Colors dedicated to seasons)
couleurs_saisons = {
    "Winter": '#2980B9', # Blue
    "Spring": '#27AE60', # Green
    "Summer": '#E74C3C', # Red
    "Fall":   '#F39C12'  # Orange
}

var_name = "anom_chl"
prefixe_fichier = "anomalies_chl"
titre_var = "Chlorophyll-a"

# ===============================================================================
# 2. PLOT LOOP (1 Graph, 4 Seasons)
# ===============================================================================
print(f"\n=== EXTRACTION {titre_var.upper()} ANOMALY TIME SERIES FOR POINT [Lat: {lat_cible}, Lon: {lon_cible}] AT {prof_cible}m ===")

fig, ax = plt.subplots(figsize=(12, 6))

# REFERENCE LINE: Dynamic Zero (Absence of anomaly)
ax.axhline(0, color='black', linestyle='-', linewidth=1.5, alpha=0.8)

toutes_valeurs = []

# Target file for 250m
nom_fichier = os.path.join(dossier_travail, f"{prefixe_fichier}_{prof_cible}_{annee_debut}_{annee_fin}.nc")

if not os.path.exists(nom_fichier): 
    print(f"  ⚠️ File not found: {nom_fichier}")
else:
    # "ANTI-CRASH" READING AND EXTRACTION
    try:
        ds = xr.open_dataset(nom_fichier)
        da = ds[var_name]
        
        # --- LOOP OVER SEASONS TO PLOT CURVES ---
        for season in seasons:
            # Step A: Filter the season
            da_saison = da.sel(season=season)
            
            # Step B: Calculate exact indices (total bypass of method='nearest')
            lats_array = da_saison.latitude.values
            lons_array = da_saison.longitude.values
            
            idx_lat = np.abs(lats_array - lat_cible).argmin()
            idx_lon = np.abs(lons_array - lon_cible).argmin()
            
            # Step C: Extract data with integer indices (.isel)
            serie = da_saison.isel(latitude=idx_lat, longitude=idx_lon)
            
            # Step D: Retrieving values and manually sorting years
            annees = serie['year'].values
            valeurs = serie.values
            
            idx_sort = np.argsort(annees)
            annees_tries = annees[idx_sort]
            valeurs_tries = valeurs[idx_sort]
            
            # Step E: Plot on the graph
            ax.plot(annees_tries, valeurs_tries, label=season, color=couleurs_saisons[season], linewidth=2.5)
            toutes_valeurs.extend(valeurs_tries[~np.isnan(valeurs_tries)])
            
        ds.close()
    except Exception as e:
        print(f"  ⚠️ Error for {prof_cible}m : {e}")

# --- SCIENTIFIC DRESSING OF THE GRAPHIC ---
ax.set_title(f"Seasonal {titre_var} Anomalies at {prof_cible}m\nRef Climatology {annee_debut}-{annee_fin} | Point: [{lat_cible}°N, {abs(lon_cible)}°W]", fontsize=13, weight='bold', pad=15)
ax.set_xlabel('Year', fontsize=12, weight='bold')
ax.set_ylabel('Chlorophyll-a Anomaly (mg/m³)', fontsize=12, weight='bold')

ax.set_xticks(annees_plot)
ax.set_xticklabels(annees_plot, rotation=45)
ax.grid(True, linestyle='--', alpha=0.5, zorder=0)

# Force the Y axis to be perfectly symmetrical around Zero
if toutes_valeurs:
    lim = max(abs(np.min(toutes_valeurs)), abs(np.max(toutes_valeurs)))
    marge = lim * 0.1 if lim > 0 else 0.05
    ax.set_ylim(-lim - marge, lim + marge)

ax.legend(title="Seasons", bbox_to_anchor=(1.02, 1), loc='upper left', borderaxespad=0., fontsize=10)
plt.tight_layout()

# BACKUP
nom_sortie = os.path.join(dossier_travail, f"TimeSeries_Saisons_{var_name}_{prof_cible}m_{lat_cible}_{abs(lon_cible)}.png")
plt.savefig(nom_sortie, dpi=300, bbox_inches='tight')
plt.close(fig)

print(f"  ✅ Saved Plot: {nom_sortie}")
print("\n" + "="*60 + "\n✅ Success: Chlorophyll Anomaly Time Series generated!")
