import xarray as xr
import copernicusmarine
import matplotlib.pyplot as plt
import numpy as np
import os

# =============================================================================
# 1. CONFIGURATION DES FIGURES
# =============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
dossier_sortie = "C:/Users/33782/Documents/MARE/Cartes_Transects_Chlorophylle"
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

# Échelles linéaires de sécurité fixées par latitude pour englober toutes les saisons
# Ajuste la valeur maximale si ton signal sature au printemps
bornes_latitude = {
    39.3: {"vmin": 0.01, "vmax": 1.0},
    39.0: {"vmin": 0.01, "vmax": 0.9},
    38.5: {"vmin": 0.01, "vmax": 0.6}
}

cmap = plt.cm.rainbow.copy()

# =============================================================================
# 2. CHARGEMENT DE LA BATHYMÉTRIE STATIQUE
# =============================================================================
print("Connexion à Copernicus Marine (Bathymétrie)...")
ds_bathy_brut = copernicusmarine.open_dataset(dataset_id="cmems_mod_ibi_phy_my_0.027deg-3D_static")

print(f"\n=== PRODUCTION DES FIGURES DE TRANSECTS DE CHL (0-{profondeur_max}m) ===")

# =============================================================================
# 3. BOUCLE DE CARTOGRAPHIE (LECTURE LOCALE)
# =============================================================================
for coupe in transects:
    lat_cible = coupe["lat"]
    lon_cote = coupe["lon_min"]
    
    fichier_nc = os.path.join(dossier_travail, f"Climatology_Transect_chl_{lat_cible}N_{annee_debut}_{annee_fin}.nc")
    
    if not os.path.exists(fichier_nc):
        print(f"⚠️ Fichier introuvable pour {lat_cible}°N. Lance d'abord le Script 1.")
        continue

    print(f"\n🚀 Tracé graphique pour la latitude : {lat_cible}°N...")
    ds_local = xr.open_dataset(fichier_nc)
    
    # Extraction géométrique précise de la bathymétrie locale
    ds_bathy = ds_bathy_brut.sel(latitude=lat_cible, method="nearest").sel(longitude=slice(lon_max, lon_cote))
    bathy_fond = ds_bathy['deptho'].values
    
    # Conversion rigoureuse en kilomètres
    dist_km = np.radians(lon_cote - ds_local.longitude.values) * rayon_terre_km * np.cos(np.radians(lat_cible))
    dist_bathy_km = np.radians(lon_cote - ds_bathy.longitude.values) * rayon_terre_km * np.cos(np.radians(lat_cible))
    
    X, Y = np.meshgrid(dist_km, ds_local.depth.values)
    
    # Récupération de tes échelles fixes pour ce transect précis
    vmin_local = bornes_latitude[lat_cible]["vmin"]
    vmax_local = bornes_latitude[lat_cible]["vmax"]
    
    for season in seasons:
        label_saison = {"Winter": "DJF", "Spring": "MAM", "Summer": "JJA", "Fall": "SON"}[season]
        
        # Extraction de la chlorophylle avec prolongement vertical (ffill) sous le fond rocheux
        chl_coupe = ds_local['clim_chl'].sel(season=season).ffill(dim='depth').values
        
        fig, ax = plt.subplots(figsize=(12, 6))
        
        # A. Fond coloré linéaire
        im = ax.pcolormesh(X, Y, chl_coupe, cmap=cmap, vmin=vmin_local, vmax=vmax_local, shading='auto')
        
        # B. Lignes de contours dynamiques et filtrées pour éviter les warnings Matplotlib
        niveaux_theoriques = np.linspace(vmin_local, vmax_local, 6)
        data_min, data_max = np.nanmin(chl_coupe), np.nanmax(chl_coupe)
        niveaux_valides = niveaux_theoriques[(niveaux_theoriques >= data_min) & (niveaux_theoriques <= data_max)]
        
        if len(niveaux_valides) > 0:
            contours = ax.contour(X, Y, chl_coupe, levels=niveaux_valides, colors='black', linewidths=0.4, alpha=0.4)
            labels = ax.clabel(contours, inline=True, fontsize=8, fmt='%.2f')
            for lbl in labels:
                lbl.set_weight('bold')
        
        # C. Remplissage solide gris du plancher océanique
        ax.fill_between(dist_bathy_km, bathy_fond, profondeur_max, color='#D5D8DC', zorder=3)
        ax.plot(dist_bathy_km, bathy_fond, color='black', linewidth=1.5, zorder=3)
        
        # D. Orientation et étiquetage
        ax.set_ylim(profondeur_max, 0) # Surface en haut
        ax.set_xlim(dist_km.max(), 0)  # Côte à droite
        ax.set_xlabel('Distance from the coast (km)', fontsize=11, weight='bold')
        ax.set_ylabel('Depth (m)', fontsize=11, weight='bold')
        
        ax.set_title(f"Climatology {season} ({label_saison}) {annee_debut}-{annee_fin}\nVertical Chlorophyll-a Transect at Lat: {lat_cible}°N (0-{profondeur_max}m)", fontsize=12, weight='bold', pad=15)
        ax.grid(linestyle=':', alpha=0.5)
        
        # E. Colorbar forcée à 7 niveaux avec affichage des extrêmes réels
        ticks_forcees = np.linspace(vmin_local, vmax_local, 7)
        cbar = fig.colorbar(im, ax=ax, pad=0.02, shrink=0.8, orientation='vertical', ticks=ticks_forcees)
        cbar.set_label('Chlorophyll-a Concentration ($mg/m^3$)', fontsize=10, weight='bold', labelpad=10)
        
        plt.tight_layout()
        
        # F. Sauvegarde
        nom_sortie = os.path.join(dossier_sortie, f"Climatology_Transect_CHL_{lat_cible}N_{season}.png")
        plt.savefig(nom_sortie, dpi=300, bbox_inches='tight')
        plt.close(fig)
        
    ds_local.close()

print("\n" + "="*60 + "\n✅ Succès : Les 12 graphiques de chlorophylle ont été enregistrés avec succès !")
