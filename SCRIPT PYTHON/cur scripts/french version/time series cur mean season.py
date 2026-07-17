import xarray as xr
import matplotlib.pyplot as plt
import numpy as np
import os

# =============================================================================
# CONFIGURATION GÉNÉRALE
# =============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
lat_cible, lon_cible = 39.0, -11.0
annee_debut, annee_fin = 2000, 2024

profondeurs = ["0_494", "MLD", "250", "400", "600"]
seasons = ["Winter", "Spring", "Summer", "Fall"]

couleurs = {"0_494": '#E74C3C', "MLD": '#F39C12', "250": '#8E44AD', "400": '#1ABC9C', "600": '#2980B9'}
labels = {"0_494": "Surface", "MLD": "MLD", "250": "250 m", "400": "400 m", "600": "600 m"}

variables = [
    ("total_uo", "Zonal Velocity UO (East/West)"),
    ("total_vo", "Meridional Velocity VO (North/South)")
]

# =============================================================================
# BOUCLE DE TRACÉ
# =============================================================================
for var_court, var_long, titre_var in variables:
    print(f"\n🚀 Génération des courbes pour : {titre_var}")
    
    for season in seasons:
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.axhline(0, color='black', linestyle='-', linewidth=1.5, alpha=0.8)
        
        toutes_valeurs = []
        
        for prof in profondeurs:
            nom_fichier = os.path.join(dossier_travail, f"courants_totaux_{prof}_{annee_debut}_{annee_fin}.nc")
            var_a_lire = var_long

            if not os.path.exists(nom_fichier): 
                print(f"  ⚠️ Introuvable : {nom_fichier}")
                continue

            # 2. LECTURE ET EXTRACTION "ANTI-CRASH"
            try:
                ds = xr.open_dataset(nom_fichier)
                da = ds[var_a_lire]
                
                # Étape A : On filtre juste la saison (pas de problème d'index ici)
                da_saison = da.sel(season=season)
                
                # Étape B : On calcule les indices exacts des coordonnées avec Numpy (Bypass total de method='nearest')
                lats_array = da_saison.latitude.values
                lons_array = da_saison.longitude.values
                
                idx_lat = np.abs(lats_array - lat_cible).argmin()
                idx_lon = np.abs(lons_array - lon_cible).argmin()
                
                # Étape C : On extrait la donnée avec les indices entiers (.isel au lieu de .sel)
                serie = da_saison.isel(latitude=idx_lat, longitude=idx_lon)
                
                # Étape D : Récupération des valeurs et tri manuel des années
                annees = serie['year'].values
                valeurs = serie.values
                
                idx_sort = np.argsort(annees)
                annees_tries = annees[idx_sort]
                valeurs_tries = valeurs[idx_sort]
                
                # Étape E : Tracé sur le graphique
                ax.plot(annees_tries, valeurs_tries, label=labels[prof], color=couleurs[prof], linewidth=2)
                toutes_valeurs.extend(valeurs_tries[~np.isnan(valeurs_tries)])
                
                ds.close()
            except Exception as e:
                print(f"  ⚠️ Erreur pour {prof}m : {e}")

        # 3. Mise en page
        ax.set_title(f"Time Series of Seasonal Mean : {titre_var} at [{lat_cible}°N, {lon_cible}°W]| {season}", fontsize=13, weight='bold')
        ax.set_ylabel('Velocity (m/s)', weight='bold')
        ax.grid(True, linestyle='--', alpha=0.5)
        
        if toutes_valeurs:
            lim = max(abs(np.min(toutes_valeurs)), abs(np.max(toutes_valeurs)))
            ax.set_ylim(-lim - 0.02, lim + 0.02)
        
        ax.legend(bbox_to_anchor=(1.02, 1), loc='upper left', borderaxespad=0.)
        plt.tight_layout()
        plt.savefig(os.path.join(dossier_travail, f"TimeSeries_{var_court}_{season}_{lat_cible}.png"), dpi=300)
        plt.close(fig)
        print(f"  ✅ Sauvegardé : TimeSeries_{var_court}_{season}.png")

print("\n" + "="*60 + "\n✅ Succès : Tous les graphiques ont été générés !")
