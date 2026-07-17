import xarray as xr
import copernicusmarine
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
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

profondeurs = ["MLD", "0_494", "250","400", "600"]
seasons_config = ["Winter", "Spring", "Summer", "Fall"]

# =============================================================================
# 🎛️ TABLEAU DE BORD DES COLORBARS SÉPARÉES (Basé sur tes extrêmes réels)
# =============================================================================
vmax_uo_manuel = {
    "MLD":   {"Winter": 0.20, "Spring": 0.21, "Summer": 0.20, "Fall": 0.21},
    "0_494": {"Winter": 0.24, "Spring": 0.28, "Summer": 0.33, "Fall": 0.21},
    "250":   {"Winter": 0.158, "Spring": 0.203, "Summer": 0.162, "Fall": 0.176},
    "400":   {"Winter": 0.16, "Spring": 0.23, "Summer": 0.19, "Fall": 0.19},
    "600":   {"Winter": 0.20, "Spring": 0.27, "Summer": 0.17, "Fall": 0.26}
}

vmax_vo_manuel = {
    "MLD":   {"Winter": 0.29, "Spring": 0.20, "Summer": 0.18, "Fall": 0.19},
    "0_494": {"Winter": 0.30, "Spring": 0.22, "Summer": 0.22, "Fall": 0.20},
    "250":   {"Winter": 0.137, "Spring": 0.188, "Summer": 0.184, "Fall": 0.17},
    "400":   {"Winter": 0.15, "Spring": 0.20, "Summer": 0.16, "Fall": 0.17},
    "600":   {"Winter": 0.17, "Spring": 0.22, "Summer": 0.19, "Fall": 0.21}
}

# Configuration de la palette de couleur (Bleu = Faible / Blanc = Normal / Rouge = Fort)
cmap_anom = plt.cm.coolwarm.copy() 
toutes_les_isobathes = [200, 300, 400, 500, 600, 700, 800, 900, 1000]
isobathes_avec_texte = [200, 400, 600, 1000]
dossier_sortie = "C:/Users/33782/Documents/MARE/"

# =============================================================================
# 2. CHARGEMENT DE LA BATHYMÉTRIE
# =============================================================================
print("Connecting to Copernicus Marine for Static Bathymetry...")
DATASET_id_bathy = "cmems_mod_ibi_phy_my_0.027deg-3D_static"
try:
    ds_bathy = copernicusmarine.open_dataset(dataset_id=DATASET_id_bathy)
    lat_min, lat_max = 36.0, 44.5
    lon_min, lon_max = -12.0, -8.0
    bathy = ds_bathy['deptho'].sel(latitude=slice(lat_min, lat_max), longitude=slice(lon_min, lon_max)).load()
except Exception as e:
    print(f"⚠️ Impossible de charger la bathymétrie : {e}. Les contours seront ignorés.")
    bathy = None

# =============================================================================
# 3. FONCTION DE TRACÉ INDIVIDUELLE (SANS FLÈCHES, SIGNES CONSERVÉS)
# =============================================================================
def tracer_frame_anom(year, season, prof, var_nom_long, donnees, vmax, chemin_sauvegarde):
    projection_cartopy = ccrs.PlateCarree()
    fig, ax = plt.subplots(figsize=(10, 8), subplot_kw={'projection': projection_cartopy})
    ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=projection_cartopy)
    
    ax.set_facecolor('#EAECEE')
    ax.add_feature(cfeature.LAND.with_scale('10m'), facecolor='#D5D8DC', zorder=3)
    ax.add_feature(cfeature.COASTLINE.with_scale('10m'), edgecolor='black', linewidth=1.0, zorder=5)
    
    lon, lat = np.meshgrid(donnees.longitude, donnees.latitude)
    
    # 🔒 VERROUILLAGE SÉCURISÉ DU ZÉRO : Force le blanc parfait sur 0.0
    norm = TwoSlopeNorm(vcenter=0., vmin=-vmax, vmax=vmax)
    
    # Cartographie des pixels d'anomalies
    im = ax.pcolormesh(
        lon, lat, donnees.values, 
        cmap=cmap_courants if 'cmap_courants' in globals() else plt.cm.coolwarm, norm=norm, 
        shading='auto', transform=projection_cartopy, zorder=1
    )
    
    # Dessin des courbes de niveau de la bathymétrie
    if bathy is not None:
        ax.contour(bathy.longitude, bathy.latitude, bathy.values, levels=toutes_les_isobathes, colors='#34495E', linewidths=0.5, alpha=0.6, transform=projection_cartopy, zorder=2)
        lignes_cles = ax.contour(bathy.longitude, bathy.latitude, bathy.values, levels=isobathes_avec_texte, colors='black', linewidths=0.8, transform=projection_cartopy, zorder=2)
        textes = ax.clabel(lignes_cles, inline=True, fmt='%d m', fontsize=8, colors='black')
        for txt in textes: txt.set_weight('bold')
        
    gl = ax.gridlines(draw_labels=True, linestyle=':', alpha=0.5, color='gray', zorder=6)
    gl.top_labels = False; gl.right_labels = False
    
    # Titre explicite et rigoureux
    titre_prof = f"Surface (MLD)" if prof == "MLD" else f"{prof}m" if prof != "0_494" else "Surface (0.494m)"
    ax.set_title(f"{var_nom_long} Anomaly Intensity ({titre_prof}) : {season} {year}\nRed = Stronger Current (+ Anomaly) | Blue = Weaker Current (- Anomaly)", fontsize=11, weight='bold', pad=15)
    
    # Graduation de la colorbar symétrique
    graduations = np.linspace(-vmax, vmax, 9)
    cbar = fig.colorbar(im, ax=ax, pad=0.03, shrink=0.8, orientation='vertical', ticks=graduations)
    cbar.set_label("Intensity Anomaly (m/s)", fontsize=10, weight='bold', labelpad=10)
    
    plt.tight_layout()
    plt.savefig(chemin_sauvegarde, dpi=150, bbox_inches='tight')
    plt.close(fig)

# =============================================================================
# 4. BOUCLE PRINCIPALE DE GÉNÉRATION DES IMAGES ET DES GIFS
# =============================================================================
print("\n" + "="*70)
print(" DÉBUT DE LA GÉNÉRATION DES GIFS D'ANOMALIES D'INTENSITÉ (|U| - |Uclim|)")
print("="*70)

for prof in profondeurs:
    print(f"\n🚀 TRAITEMENT DE LA PROFONDEUR : {prof}")
    
    fichier_uo = os.path.join(dossier_travail, f"anomalies_uo_{prof}_2000_2024.nc")
    fichier_vo = os.path.join(dossier_travail, f"anomalies_vo_{prof}_2000_2024.nc")
    
    try:
        ds_uo = xr.open_dataset(fichier_uo)
        ds_vo = xr.open_dataset(fichier_vo)
    except FileNotFoundError:
        print(f"⚠️ Fichiers NetCDF d'anomalies introuvables pour {prof}.")
        continue

    for season in seasons_config:
        print(f"  -> Traitement de la saison : {season}...")
        
        vmax_uo = vmax_uo_manuel[prof][season]
        vmax_vo = vmax_vo_manuel[prof][season]
        
        # Dossiers temporaires pour stocker les images PNG individuelles
        dossier_frames_uo = os.path.join(dossier_travail, f"Frames_Intensity_UO_{prof}_{season}")
        dossier_frames_vo = os.path.join(dossier_travail, f"Frames_Intensity_VO_{prof}_{season}")
        os.makedirs(dossier_frames_uo, exist_ok=True)
        os.makedirs(dossier_frames_vo, exist_ok=True)
        
        frames_uo = []
        frames_vo = []
        
        uo_saison = ds_uo['anom_uo'].sel(season=season)
        vo_saison = ds_vo['anom_vo'].sel(season=season)
        
        for year in range(annee_debut, annee_fin + 1):
            try:
                uo_annee = uo_saison.sel(year=year).load()
                vo_annee = vo_saison.sel(year=year).load()
                
                if np.isnan(uo_annee).all() or np.isnan(vo_annee).all():
                    continue
            except KeyError:
                continue

            # --- FRAME UO ---
            nom_frame_uo = os.path.join(dossier_frames_uo, f"frame_uo_{year}.png")
            tracer_frame_anom(year, season, prof, "Zonal Velocity (UO)", uo_annee, vmax_uo, nom_frame_uo)
            frames_uo.append(nom_frame_uo)

            # --- FRAME VO ---
            nom_frame_vo = os.path.join(dossier_frames_vo, f"frame_vo_{year}.png")
            tracer_frame_anom(year, season, prof, "Meridional Velocity (VO)", vo_annee, vmax_vo, nom_frame_vo)
            frames_vo.append(nom_frame_vo)

        # --- ASSEMBLAGE EN SÉRIES ANIMÉES GIF ---
        if frames_uo:
            images_uo = [Image.open(f) for f in frames_uo]
            nom_gif_uo = os.path.join(dossier_travail, f"GIF_Intensity_UO_{prof}_{season}.gif")
            images_uo[0].save(nom_gif_uo, save_all=True, append_images=images_uo[1:], duration=vitesse_gif_ms, loop=0)
            print(f"     => [OK] Saved Zonal GIF : {nom_gif_uo}")
            
        if frames_vo:
            images_vo = [Image.open(f) for f in frames_vo]
            nom_gif_vo = os.path.join(dossier_travail, f"GIF_Intensity_VO_{prof}_{season}.gif")
            images_vo[0].save(nom_gif_vo, save_all=True, append_images=images_vo[1:], duration=vitesse_gif_ms, loop=0)
            print(f"     => [OK] Saved Meridional GIF : {nom_gif_vo}")

    ds_uo.close()
    ds_vo.close()

print("\n" + "="*70)
print(" 🚀 TERMINÉ AVEC SUCCÈS ! Vos 32 nouveaux GIFs d'intensité pure sont prêts.")
print("="*70)
