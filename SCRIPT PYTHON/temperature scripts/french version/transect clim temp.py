import xarray as xr
import copernicusmarine
import matplotlib.pyplot as plt
import numpy as np
import os

# =============================================================================
# 1. CONFIGURATION
# =============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
dossier_sortie = "C:/Users/33782/Documents/MARE/Cartes_Transects"
os.makedirs(dossier_sortie, exist_ok=True)

annee_debut = 2000
annee_fin = 2024
profondeur_max = 400
lon_max = -11.5 
rayon_terre_km = 6371.0

transects = [
    {"lat": 39.3, "lon_min": -9.36},
    {"lat": 39.0, "lon_min": -9.439},
    {"lat": 38.5, "lon_min": -9.17}
]

seasons = ["Winter", "Spring", "Summer", "Fall"]

# Tes échelles par saison (Adaptées au 0-400m)
bornes_transect = {
    "Winter": {"vmin": 11.6, "vmax": 17.3},
    "Spring": {"vmin": 11.6, "vmax": 17.0},
    "Summer": {"vmin": 11.6, "vmax": 21.0}, 
    "Fall":   {"vmin": 11.6, "vmax": 20.5}
}

cmap = plt.cm.rainbow.copy()

# =============================================================================
# 2. CONNEXION BATHYMÉTRIE
# =============================================================================
print("Connexion à Copernicus Marine (Bathymétrie)...")
ds_bathy_brut = copernicusmarine.open_dataset(dataset_id="cmems_mod_ibi_phy_my_0.027deg-3D_static")

print(f"\n=== TRACÉ DES TRANSECTS (Lecture Locale) ===")

# =============================================================================
# 3. BOUCLE DE TRACÉ
# =============================================================================
for coupe in transects:
    lat_cible = coupe["lat"]
    lon_cote = coupe["lon_min"]
    
    fichier_nc = os.path.join(dossier_travail, f"Climatology_Transect_temp_{lat_cible}N_{annee_debut}_{annee_fin}.nc")
    
    if not os.path.exists(fichier_nc):
        print(f"⚠️ Fichier introuvable pour {lat_cible}°N. Exécute le script 1 d'abord.")
        continue

    print(f"\n🚀 Tracé du transect Lat: {lat_cible}°N...")
    
    # Lecture locale de tes données pré-calculées
    ds_local = xr.open_dataset(fichier_nc)
    
    # Masque bathymétrique spécifique à cette latitude
    ds_bathy = ds_bathy_brut.sel(latitude=lat_cible, method="nearest").sel(longitude=slice(lon_max, lon_cote))
    bathy_fond = ds_bathy['deptho'].values
    
    # Calcul des distances X en km
    longitudes_temp = ds_local.longitude.values
    distance_km = np.radians(lon_cote - longitudes_temp) * rayon_terre_km * np.cos(np.radians(lat_cible))
    
    longitudes_bathy = ds_bathy.longitude.values
    distance_bathy_km = np.radians(lon_cote - longitudes_bathy) * rayon_terre_km * np.cos(np.radians(lat_cible))
    
    profondeurs = ds_local.depth.values
    
    for season in seasons:
        # Extraction et "ffill" pour coller aux rochers
        temp_coupe = ds_local['clim_thetao'].sel(season=season).ffill(dim='depth').values
        
        vmin_local = bornes_transect[season]["vmin"]
        vmax_local = bornes_transect[season]["vmax"]
        
        fig, ax = plt.subplots(figsize=(12, 6))
        
        # A. Fond coloré
        X, Y = np.meshgrid(distance_km, profondeurs)
        im = ax.pcolormesh(X, Y, temp_coupe, cmap=cmap, vmin=vmin_local, vmax=vmax_local, shading='auto')
        
        # B. Isothermes (Contours noirs discrets)
        contours = ax.contour(X, Y, temp_coupe, levels=np.arange(int(vmin_local), int(vmax_local) + 1, 1), colors='black', linewidths=0.4, alpha=0.4)
        ax.clabel(contours, inline=True, fontsize=8, fmt='%d °C')
        
        # C. Plancher océanique
        ax.fill_between(distance_bathy_km, bathy_fond, profondeur_max, color='#D5D8DC', zorder=3)
        ax.plot(distance_bathy_km, bathy_fond, color='black', linewidth=1.5, zorder=3)
        
        # D. Habillage
        ax.set_ylim(profondeur_max, 0)
        ax.set_xlim(distance_km.max(), 0)
        ax.set_xlabel('Distance from the coast (km)', fontsize=11, weight='bold')
        ax.set_ylabel('Depth (m)', fontsize=11, weight='bold')
        
        ax.set_title(f"Climatology {season} (2000-2024)\nVertical Temperature Transect at Lat: {lat_cible}°N (0-{profondeur_max}m)", fontsize=12, weight='bold', pad=15)
        ax.grid(linestyle=':', alpha=0.5)
        
        cbar = fig.colorbar(im, ax=ax, pad=0.02, shrink=0.8, orientation='vertical')
        cbar.set_label('Potential Temperature (°C)', fontsize=10, weight='bold', labelpad=10)
        
        plt.tight_layout()
        nom_sortie = os.path.join(dossier_sortie, f"Climatology_Transect_temp_{lat_cible}N_{season}.png")
        plt.savefig(nom_sortie, dpi=300, bbox_inches='tight')
        plt.close(fig)
        
    ds_local.close()

print("\n" + "="*60 + "\n✅ Succès : Les 12 graphiques de transects ont été générés instantanément !")
