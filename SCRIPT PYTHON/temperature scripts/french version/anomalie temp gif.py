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

profondeurs = ["0_494","MLD","250","400","600"]
seasons_config = ["Winter", "Spring", "Summer", "Fall"]

# =============================================================================
# 🎛️ TABLEAU DE BORD DES ANOMALIES MAXIMALES (Ajustable à la main)
# =============================================================================
# Définit ici le niveau de saturation maximum (+/- vmax) pour chaque cas
vmax_temp_manuel = {
    "0_494":   {"Winter": 1.97, "Spring": 1.83, "Summer": 2.62, "Fall": 2.85},
    "MLD":   {"Winter": 2.10, "Spring": 1.81, "Summer": 2.67, "Fall": 3.52},
    "250":   {"Winter": 1.034, "Spring": 0.84, "Summer": 0.730, "Fall": 0.73},
    "400":   {"Winter": 0.70, "Spring": 0.77, "Summer": 0.81, "Fall": 0.76},
    "600":   {"Winter": 1.13, "Spring": 1.14, "Summer": 1.02, "Fall": 1.17}
}

# Déclaration des IDs (Sans espaces bizarres avant)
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
def tracer_carte_temp(year, season, prof, donnees, vmax, dossier_out):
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
    ax.set_title(f"Temperature Anomaly ({titre_prof}) : {season} {year}\nValue range: [-{vmax} to +{vmax}] mg/m³", fontsize=12, weight='bold', pad=15)
    
    # Génération stricte des 9 graduations (linspace avec extrêmes et le 0.0 pile au milieu)
    graduations = np.linspace(-vmax, vmax, 9)
    graduations[0] = -vmax
    graduations[-1] = vmax
    
    cbar = fig.colorbar(im, ax=ax, pad=0.03, shrink=0.8, orientation='vertical', ticks=graduations)
    cbar.set_label("Temperature Anomaly (°C)", fontsize=10, weight='bold', labelpad=10)
    
    plt.tight_layout()
    nom_img = os.path.join(dossier_out, f"frame_temp_{year}_{profondeurs}.png")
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
    fichier_temp = os.path.join(dossier_travail, f"anomalies_temp_{prof}_{annee_debut}_{annee_fin}.nc")
    
    if not os.path.exists(fichier_temp):
        print(f"⚠️ Fichier introuvable pour la profondeur {prof} : {fichier_temp}")
        continue
        
    ds_temp = xr.open_dataset(fichier_temp)

    for season in seasons_config:
        print(f"  -> Génération des frames pour la saison : {season}...")
        
        vmax_temp = vmax_temp_manuel[prof][season]
        
        # Dossier spécifique pour isoler les images de cette animation
        dossier_frames_temp = os.path.join(dossier_travail, f"Frames_temp_{prof}_{season}")
        os.makedirs(dossier_frames_temp, exist_ok=True)
        
        frames_fichiers_temp = []
        temp_saison = ds_temp['anom_temp'].sel(season=season)
        
        for year in range(annee_debut, annee_fin + 1):
            try:
                temp_annee = temp_saison.sel(year=year).load()
                
                # Sécurité : Si la carte ne contient que des données manquantes, on ignore l'image
                if np.isnan(temp_annee).all():
                    continue
            except KeyError:
                continue

            # Création de la frame individuelle
            img_temp = tracer_carte_temp(year, season, prof, temp_annee, vmax_temp, dossier_frames_temp)
            frames_fichiers_temp.append(img_temp)

        # --- ASSEMBLAGE FINAL DU COMPILÉ GIF ---
        if frames_fichiers_temp:
            images_temp = [Image.open(f) for f in frames_fichiers_temp]
            nom_gif_temp = os.path.join(dossier_travail, f"GIF_temp_{prof}_{season}.gif")
            
            # Sauvegarde physique de l'animation
            images_temp[0].save(
                nom_gif_temp, 
                save_all=True, 
                append_images=images_temp[1:], 
                duration=vitesse_gif_ms, 
                loop=0
            )
            

    ds_temp.close()

print("\n" + "="*70)
print(" SUCCÈS : Toutes tes animations d'anomalies CHL (Rainbow) sont disponibles.")
print("="*70)
