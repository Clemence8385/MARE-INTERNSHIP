import xarray as xr
import copernicusmarine
import matplotlib.pyplot as plt
import numpy as np
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import os
from PIL import Image

# =============================================================================
# 1. CONFIGURATION GÉNÉRALE ET CHEMINS
# =============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
annee_debut = 2000
annee_fin = 2024
vitesse_gif_ms = 600

profondeurs = ["0_494", "MLD","250", "400", "600"]
seasons_config = ["Winter", "Spring", "Summer", "Fall"]

# =============================================================================
# 🎛️ TABLEAU DE BORD DES ANOMALIES MAXIMALES (Ajustable à la main)
# =============================================================================
# Définit ici le niveau de saturation maximum (+/- vmax) pour chaque cas
vmax_chl_manuel = {
    "0_494": {"Winter": 1.0943, "Spring": 1.76, "Summer": 1.96, "Fall": 1.4},
    "MLD":   {"Winter": 0.73, "Spring":0.92, "Summer": 0.88, "Fall": 0.78},
    "250":   {"Winter": 0.030, "Spring": 0.057, "Summer": 0.014, "Fall": 0.013},
    "400":   {"Winter": 0.048, "Spring": 0.05, "Summer": 0.0175, "Fall": 0.0154},
    "600":   {"Winter": 0.023, "Spring": 0.01, "Summer": 0.007, "Fall": 0.008}
}

# Déclaration des IDs (Sans espaces bizarres avant)
DATASET_id_bathy = "cmems_mod_ibi_phy-cur_my_0.027deg_P1M-m"
DATASET_id_bathy_static = "cmems_mod_ibi_phy_my_0.027deg-3D_static"
    
ds_bathy = copernicusmarine.open_dataset(dataset_id=DATASET_id_bathy_static)

lat_min, lat_max = 36.0, 44.5
lon_min, lon_max = -12.0, -8.0
bathy = ds_bathy['deptho'].sel(latitude=slice(lat_min, lat_max), longitude=slice(lon_min, lon_max)).load()

toutes_les_isobathes = [200, 300, 400, 500, 600, 700, 800, 900, 1000]
isobathes_avec_texte = [200,400,600, 1000]


cmap_anom = plt.cm.coolwarm.copy()

# =============================================================================
# 3. FONCTION DE TRACÉ DÉDIÉE SANS QUIVER (Champ scalaire)
# =============================================================================
def tracer_carte_chl(year, season, prof, donnees, vmax, dossier_out):
    projection = ccrs.PlateCarree()
    fig, ax = plt.subplots(figsize=(10, 8), subplot_kw={'projection': projection})
    ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=projection)
    
    ax.set_facecolor('#EAECEE') # Gris clair pour les NaN (Terre ferme / données manquantes)
    ax.add_feature(cfeature.LAND.with_scale('10m'), facecolor='#D5D8DC', zorder=3)
    ax.add_feature(cfeature.COASTLINE.with_scale('10m'), edgecolor='black', linewidth=1.0, zorder=5)
    
    lon, lat = np.meshgrid(donnees.longitude, donnees.latitude)
    
    # Cartographie de l'anomalie de chlorophylle
    im = ax.pcolormesh(
        lon, lat, donnees.values, 
        cmap=cmap_anom, vmin=-vmax, vmax=vmax, 
        shading='auto', transform=projection, zorder=1
    )
    
    # Masque de la bathymétrie
    ax.contour(bathy.longitude, bathy.latitude, bathy.values, levels=toutes_les_isobathes, colors='#34495E', linewidths=0.5, alpha=0.6, transform=projection, zorder=2)
    lignes_cles = ax.contour(bathy.longitude, bathy.latitude, bathy.values, levels=isobathes_avec_texte, colors='black', linewidths=0.8, transform=projection, zorder=2)
    ax.clabel(lignes_cles, inline=True, fmt='%d m', fontsize=8, colors='black')
    
    gl = ax.gridlines(draw_labels=True, linestyle=':', alpha=0.5, color='gray', zorder=6)
    gl.top_labels = False; gl.right_labels = False
    
    # Gestion de la nomenclature stricte des profondeurs
    titre_prof = "Mixed Layer Depth (MLD)" if prof == "MLD" else f"{prof}m" if prof != "0_494" else "Surface (0.494m)"
    ax.set_title(f"Chlorophyll-a Anomaly ({titre_prof}) : {season} {year}\nValue range: [-{vmax} to +{vmax}] mg/m³", fontsize=12, weight='bold', pad=15)
    
    # Génération stricte des 9 graduations (linspace avec extrêmes et le 0.0 pile au milieu)
    graduations = np.linspace(-vmax, vmax, 9)
    graduations[0] = -vmax
    graduations[-1] = vmax
    
    cbar = fig.colorbar(im, ax=ax, pad=0.03, shrink=0.8, orientation='vertical', ticks=graduations)
    cbar.set_label("Chlorophyll-a Anomaly (mg/m³)", fontsize=10, weight='bold', labelpad=10)
    
    plt.tight_layout()
    nom_img = os.path.join(dossier_out, f"frame_CHL_{year}.png")
    plt.savefig(nom_img, dpi=150, bbox_inches='tight')
    plt.close(fig)
    
    return nom_img

# =============================================================================
# 4. BOUCLE PRINCIPALE DE CRÉATION DES GIFS CHL
# =============================================================================
print("\n" + "="*70)
print(" DÉBUT DE LA CRÉATION DES SÉRIES ANIMÉES CHLOROPHYLLE")
print("="*70)

for prof in profondeurs:
    print(f"\n🚀 TRAITEMENT DE LA PROFONDEUR : {prof}")
    
    # Connexion à tes datasets locaux d'anomalies de chlorophylle
    fichier_chl = os.path.join(dossier_travail, f"anomalies_chl_{prof}_{annee_debut}_{annee_fin}.nc")
    
    if not os.path.exists(fichier_chl):
        print(f"⚠️ Fichier introuvable pour la profondeur {prof} : {fichier_chl}")
        continue
        
    ds_chl = xr.open_dataset(fichier_chl)

    for season in seasons_config:
        print(f"  -> Génération des frames pour la saison : {season}...")
        
        vmax_chl = vmax_chl_manuel[prof][season]
        
        # Dossier spécifique pour isoler les images de cette animation
        dossier_frames_chl = os.path.join(dossier_travail, f"Frames_CHL_{prof}_{season}")
        os.makedirs(dossier_frames_chl, exist_ok=True)
        
        frames_fichiers_chl = []
        chl_saison = ds_chl['anom_chl'].sel(season=season)
        
        for year in range(annee_debut, annee_fin + 1):
            try:
                chl_annee = chl_saison.sel(year=year).load()
                
                # Sécurité : Si la carte ne contient que des données manquantes, on ignore l'image
                if np.isnan(chl_annee).all():
                    continue
            except KeyError:
                continue

            # Création de la frame individuelle
            img_chl = tracer_carte_chl(year, season, prof, chl_annee, vmax_chl, dossier_frames_chl)
            frames_fichiers_chl.append(img_chl)

        # --- ASSEMBLAGE FINAL DU COMPILÉ GIF ---
        if frames_fichiers_chl:
            images_chl = [Image.open(f) for f in frames_fichiers_chl]
            nom_gif_chl = os.path.join(dossier_travail, f"GIF_CHL_{prof}_{season}.gif")
            
            # Sauvegarde physique de l'animation
            images_chl[0].save(
                nom_gif_chl, 
                save_all=True, 
                append_images=images_chl[1:], 
                duration=vitesse_gif_ms, 
                loop=0
            )
            print(f"     => ✅ GIF CHL généré avec succès : {nom_gif_chl}")

    ds_chl.close()

print("\n" + "="*70)
print(" SUCCÈS : Toutes tes animations d'anomalies CHL (Rainbow) sont disponibles.")
print("="*70)
