import xarray as xr
import copernicusmarine
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import numpy as np
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import os

# =============================================================================
# 1. CONFIGURATION GÉNÉRALE ET CHEMINS
# =============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
dossier_sortie = os.path.join(dossier_travail, "Cartes_Climatologie_Courants")
os.makedirs(dossier_sortie, exist_ok=True)

annee_debut = 2000
annee_fin = 2024

# TOUTES tes profondeurs réunies ici
profondeurs = ["0_494", "MLD", "250", "400", "600"]
seasons_config = ["Winter", "Spring", "Summer", "Fall"]

# =============================================================================
# 🎛️ BORNES FIXES ET SYMÉTRIQUES PAR PROFONDEUR
# J'ai extrait le maximum absolu de tes anciens tableaux pour chaque profondeur.
# L'échelle ira de -limite à +limite pour toutes les saisons d'une même profondeur.
# =============================================================================

limite_symetrique_uo = {
    "0_494": 0.15,
    "MLD":   0.13,
    "250":   0.10,
    "400":   0.10,
    "600":   0.11
}

limite_symetrique_vo = {
    "0_494": 0.15,
    "MLD":   0.15,
    "250":   0.17,
    "400":   0.14,
    "600":   0.20
}

# =============================================================================
# 2. CHARGEMENT DE LA BATHYMÉTRIE
# =============================================================================
print("Connexion à Copernicus pour la bathymétrie de fond...")
DATASET_id_bathy = "cmems_mod_ibi_phy_my_0.027deg-3D_static"
try:
    ds_bathy = copernicusmarine.open_dataset(dataset_id=DATASET_id_bathy)
    lat_min, lat_max = 36.0, 44.5
    lon_min, lon_max = -12.0, -8.0
    bathy = ds_bathy['deptho'].sel(latitude=slice(lat_min, lat_max), longitude=slice(lon_min, lon_max)).load()
    toutes_les_isobathes = [200, 300, 400, 500, 600, 700, 800, 900, 1000]
    isobathes_avec_texte = [200, 400, 600, 1000]
except Exception as e:
    print(f"⚠️ Erreur bathymétrie : {e}. Contour ignoré.")
    bathy = None

# Palette Divergente : Bleu = Négatif, Blanc = Zéro, Rouge = Positif
cmap_courants = plt.cm.coolwarm.copy()

# =============================================================================
# 3. FONCTION DE TRACÉ DÉDIÉE (AVEC SYMÉTRIE ET GRADUATIONS FORCÉES)
# =============================================================================
def tracer_carte_clim(season, prof, var_name_long, donnees, v_limite, nom_fichier_out):
    projection = ccrs.PlateCarree()
    fig, ax = plt.subplots(figsize=(10, 8), subplot_kw={'projection': projection})
    ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=projection)
    
    # Fond terre ferme
    ax.set_facecolor('#EAECEE')
    ax.add_feature(cfeature.LAND.with_scale('10m'), facecolor='#D5D8DC', zorder=3)
    ax.add_feature(cfeature.COASTLINE.with_scale('10m'), edgecolor='black', linewidth=1.0, zorder=5)
    
    lon, lat = np.meshgrid(donnees.longitude, donnees.latitude)
    
    # 🔒 VERROUILLAGE DU ZÉRO ET SYMÉTRIE PARFAITE (-v_limite à +v_limite)
    norm = TwoSlopeNorm(vcenter=0., vmin=-v_limite, vmax=v_limite)
    
    # Tracé des données
    im = ax.pcolormesh(
        lon, lat, donnees.values, 
        cmap=cmap_courants, norm=norm, 
        shading='auto', transform=projection, zorder=1
    )
    
    # Masque de la bathymétrie
    if bathy is not None:
        ax.contour(bathy.longitude, bathy.latitude, bathy.values, levels=toutes_les_isobathes, colors='#34495E', linewidths=0.5, alpha=0.6, transform=projection, zorder=2)
        lignes_cles = ax.contour(bathy.longitude, bathy.latitude, bathy.values, levels=isobathes_avec_texte, colors='black', linewidths=0.8, transform=projection, zorder=2)
        textes = ax.clabel(lignes_cles, inline=True, fmt='%d m', fontsize=8, colors='black')
        for txt in textes: txt.set_weight('bold')
    
    # Grille
    gl = ax.gridlines(draw_labels=True, linestyle=':', alpha=0.5, color='gray', zorder=6)
    gl.top_labels = False; gl.right_labels = False
    
    # Titre dynamique
    titre_prof = "Surface (MLD)" if prof == "MLD" else f"{prof}m" if prof != "0_494" else "Surface (0.494m)"
    direction = "(+ East / - West)" if "UO" in var_name_long else "(+ North / - South)"
    
    ax.set_title(f"Climatology {annee_debut}-{annee_fin} : {var_name_long}\nDepth: {titre_prof} | Season: {season}", fontsize=12, weight='bold', pad=15)
    
    # ---------------------------------------------------------------------
    # 🎯 AFFICHAGE FORCÉ DES EXTRÊMES SUR LA COLORBAR
    # ---------------------------------------------------------------------
    # Crée 7 graduations exactes allant de -v_limite à +v_limite
    ticks_forcees = np.linspace(-v_limite, v_limite, 7)
    
    cbar = fig.colorbar(im, ax=ax, pad=0.03, shrink=0.8, orientation='vertical', ticks=ticks_forcees)
    cbar.set_label(f"Velocity {direction} (m/s)", fontsize=10, weight='bold', labelpad=10)
    
    plt.tight_layout()
    plt.savefig(nom_fichier_out, dpi=300, bbox_inches='tight')
    plt.close(fig)

# =============================================================================
# 4. BOUCLE PRINCIPALE DE LECTURE ET DE CRÉATION
# =============================================================================
print("\n" + "="*70)
print(" DÉBUT DU TRACÉ DES CLIMATOLOGIES DE COURANTS (UO & VO)")
print("="*70)

for prof in profondeurs:
    print(f"\n🚀 TRAITEMENT DE LA PROFONDEUR : {prof}")
    fichier_courants = os.path.join(dossier_travail, f"courants_totaux_{prof}_{annee_debut}_{annee_fin}.nc")
    var_uo, var_vo = 'total_uo', 'total_vo'
    
    try:
        ds = xr.open_dataset(fichier_courants)
    except FileNotFoundError:
        print(f"⚠️ Fichier introuvable pour {prof}. As-tu bien exécuté le script de création ?")
        continue

    # Récupération de la limite symétrique unique pour cette profondeur
    v_limite_u = limite_symetrique_uo[prof]
    v_limite_v = limite_symetrique_vo[prof]

    for season in seasons_config:
        print(f"  -> Tracé pour la saison : {season}...")
        
        # 2. Calcul de la climatologie
        clim_uo = ds[var_uo].sel(season=season).mean(dim='year').load()
        clim_vo = ds[var_vo].sel(season=season).mean(dim='year').load()
        
        # 3. Tracé des deux cartes
        nom_uo = os.path.join(dossier_sortie, f"Climatology_UO_{prof}_{season}.png")
        tracer_carte_clim(season, prof, "Zonal Velocity (UO)", clim_uo, v_limite_u, nom_uo)
        
        nom_vo = os.path.join(dossier_sortie, f"Climatology_VO_{prof}_{season}.png")
        tracer_carte_clim(season, prof, "Meridional Velocity (VO)", clim_vo, v_limite_v, nom_vo)

    ds.close()

print("\n" + "="*70)
print(f" ✅ SUCCÈS : Tes 40 cartes (UO et VO) sont générées avec une colorbar fixe par profondeur et parfaitement symétrique !")
print("="*70)
