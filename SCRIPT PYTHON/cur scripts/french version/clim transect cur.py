import xarray as xr
import copernicusmarine
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import numpy as np
import os

# =============================================================================
# 1. CONFIGURATION
# =============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
dossier_sortie = "C:/Users/33782/Documents/MARE/Cartes_Transects_Courants"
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

# =============================================================================
# 🎛️ BORNES SYMÉTRIQUES FIXES
# L'échelle ira de -limite à +limite pour garantir le blanc absolu sur 0.0 m/s
# =============================================================================
limite_symetrique = {
    "uo": 0.1, # Échelle forcée de -0.25 à +0.25 m/s
    "vo": 0.1  # Échelle forcée de -0.35 à +0.35 m/s
}

cmap = plt.cm.seismic.copy()

# =============================================================================
# 2. CONNEXION BATHYMÉTRIE
# =============================================================================
print("Connexion à Copernicus Marine (Bathymétrie)...")
ds_bathy_brut = copernicusmarine.open_dataset(dataset_id="cmems_mod_ibi_phy_my_0.027deg-3D_static")

# =============================================================================
# 3. FONCTION DE TRACÉ DÉDIÉE
# =============================================================================
def tracer_transect(X, Y, data, distance_bathy, fond_bathy, limite, titre, label_cbar, nom_out):
    fig, ax = plt.subplots(figsize=(12, 6))
    
    # 🔒 VERROU MATHÉMATIQUE DU ZÉRO ET DE LA SYMÉTRIE
    norm = TwoSlopeNorm(vcenter=0., vmin=-limite, vmax=limite)
    
    # Fond coloré
    im = ax.pcolormesh(X, Y, data, cmap=cmap, norm=norm, shading='auto')
    
    # Contours : Ligne Zéro marquée, autres lignes discrètes
    contours_zero = ax.contour(X, Y, data, levels=[0.0], colors='black', linewidths=1.5, linestyles='--')
    labels_zero = ax.clabel(contours_zero, inline=True, fontsize=10, fmt='0 m/s')
    
    # Correction : On met en gras en itérant sur les textes générés
    for lbl in labels_zero:
        lbl.set_weight('bold')


    # 🛠️ CORRECTION FLOTTANTS : On utilise linspace et on arrondit pour bien isoler le 0 pur
    niveaux_autres = np.round(np.linspace(-limite, limite, 9), 4)
    niveaux_autres = niveaux_autres[niveaux_autres != 0.0] # On enlève le zéro avec succès
    
    # 🛡️ FILTRAGE : On ne garde que les niveaux qui existent réellement dans les données
    data_min = np.nanmin(data)
    data_max = np.nanmax(data)
    niveaux_valides = niveaux_autres[(niveaux_autres >= data_min) & (niveaux_autres <= data_max)]
    
    if len(niveaux_valides) > 0:
        contours = ax.contour(X, Y, data, levels=niveaux_valides, colors='black', linewidths=0.4, alpha=0.4)
        ax.clabel(contours, inline=True, fontsize=8, fmt='%.2f') 
    # Plancher océanique
    ax.fill_between(distance_bathy, fond_bathy, profondeur_max, color='#D5D8DC', zorder=3)
    ax.plot(distance_bathy, fond_bathy, color='black', linewidth=1.5, zorder=3)
    
    # Esthétique axes
    ax.set_ylim(profondeur_max, 0)
    ax.set_xlim(X.max(), 0)
    ax.set_xlabel('Distance from the coast (km)', fontsize=11, weight='bold')
    ax.set_ylabel('Depth (m)', fontsize=11, weight='bold')
    ax.set_title(titre, fontsize=12, weight='bold', pad=15)
    ax.grid(linestyle=':', alpha=0.5)
    
    # 🎯 TICKS FORCÉS SUR LA COLORBAR
    ticks_forcees = np.linspace(-limite, limite, 7)
    cbar = fig.colorbar(im, ax=ax, pad=0.02, shrink=0.8, orientation='vertical', ticks=ticks_forcees)
    cbar.set_label(label_cbar, fontsize=10, weight='bold', labelpad=10)
    
    plt.tight_layout()
    plt.savefig(nom_out, dpi=300, bbox_inches='tight')
    plt.close(fig)

# =============================================================================
# 4. BOUCLE DE LECTURE ET TRACÉ
# =============================================================================
print(f"\n=== TRACÉ DES TRANSECTS DE COURANTS (Lecture Locale) ===")

for coupe in transects:
    lat_cible = coupe["lat"]
    lon_cote = coupe["lon_min"]
    
    fichier_nc = os.path.join(dossier_travail, f"Climatology_Transect_uv_{lat_cible}N_{annee_debut}_{annee_fin}.nc")
    
    if not os.path.exists(fichier_nc):
        print(f"⚠️ Fichier introuvable pour {lat_cible}°N. Exécute le script 1 d'abord.")
        continue

    print(f"\n🚀 Tracé du transect Lat: {lat_cible}°N...")
    ds_local = xr.open_dataset(fichier_nc)
    
    # Préparation géométrique (Bathymétrie et Distances)
    ds_bathy = ds_bathy_brut.sel(latitude=lat_cible, method="nearest").sel(longitude=slice(lon_max, lon_cote))
    bathy_fond = ds_bathy['deptho'].values
    
    dist_km = np.radians(lon_cote - ds_local.longitude.values) * rayon_terre_km * np.cos(np.radians(lat_cible))
    dist_bathy_km = np.radians(lon_cote - ds_bathy.longitude.values) * rayon_terre_km * np.cos(np.radians(lat_cible))
    
    X, Y = np.meshgrid(dist_km, ds_local.depth.values)
    
    for season in seasons:
        label_saison = {"Winter": "DJF", "Spring": "MAM", "Summer": "JJA", "Fall": "SON"}[season]
        
        # Extraction avec prolongement sous la roche (ffill)
        uo_coupe = ds_local['clim_uo'].sel(season=season).ffill(dim='depth').values
        vo_coupe = ds_local['clim_vo'].sel(season=season).ffill(dim='depth').values
        
        # --- TRACÉ UO (Zonal) ---
        titre_uo = f"Climatology {season} ({label_saison}) {annee_debut}-{annee_fin}\nEastward Velocity (UO) Transect at Lat: {lat_cible}°N"
        label_uo = 'Velocity (uo in m/s)\nBlue = West (Offshore) | Red = East (Towards Coast)'
        nom_uo = os.path.join(dossier_sortie, f"Climatology_Transect_UO_{lat_cible}N_{season}.png")
        tracer_transect(X, Y, uo_coupe, dist_bathy_km, bathy_fond, limite_symetrique["uo"], titre_uo, label_uo, nom_uo)
        
        # --- TRACÉ VO (Méridien) ---
        titre_vo = f"Climatology {season} ({label_saison}) {annee_debut}-{annee_fin}\nNorthward Velocity (VO) Transect at Lat: {lat_cible}°N"
        label_vo = 'Velocity (vo in m/s)\nBlue = South | Red = North'
        nom_vo = os.path.join(dossier_sortie, f"Climatology_Transect_VO_{lat_cible}N_{season}.png")
        tracer_transect(X, Y, vo_coupe, dist_bathy_km, bathy_fond, limite_symetrique["vo"], titre_vo, label_vo, nom_vo)

    ds_local.close()

print("\n" + "="*60 + "\n✅ Succès : Tous les transects de courants (UO et VO) ont été générés !")
