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
dossier_sortie_principal = "C:/Users/33782/Documents/MARE/Cartes_Annuelles_Courants"
os.makedirs(dossier_sortie_principal, exist_ok=True)

annee_debut = 2000
annee_fin = 2024

# Zone géographique
lat_min, lat_max = 36.0, 44.5
lon_min, lon_max = -12.0, -8.0

profondeurs = ["0_494", "250", "MLD", "400", "600"]
seasons = ["Winter", "Spring", "Summer", "Fall"]

# =============================================================================
# 🎛️ TABLEAU DE BORD : LIMITES SYMÉTRIQUES MANUELLES
# Renseigne uniquement la valeur maximale absolue. 
# Le script créera automatiquement l'échelle de -limite à +limite.
# =============================================================================
limites_uo = {
    "0_494": 0.15,  # L'échelle sera de -0.30 à +0.30 m/s
    "MLD":   0.13,
    "250":   0.10,
    "400":   0.10,
    "600":   0.11
}

limites_vo = {
    "0_494": 0.15,  # L'échelle sera de -0.35 à +0.35 m/s
    "MLD":   0.15,
    "250":   0.15,
    "400":   0.14,
    "600":   0.20
}

# Palette divergente adaptée aux courants
cmap_courants = plt.cm.coolwarm.copy()

# =============================================================================
# 2. CHARGEMENT DE LA BATHYMÉTRIE
# =============================================================================
print("Connexion à Copernicus Marine (Bathymétrie)...")
DATASET_id_bathy = "cmems_mod_ibi_phy_my_0.027deg-3D_static"
try:
    ds_bathy = copernicusmarine.open_dataset(dataset_id=DATASET_id_bathy)
    ds_b = ds_bathy.sel(latitude=slice(lat_min, lat_max), longitude=slice(lon_min, lon_max))
    bathy = ds_b['deptho'].load()
    toutes_les_isobathes = [200, 300, 400, 500, 600, 700, 800, 900, 1000]
    isobathes_avec_texte = [200, 400, 600, 1000]
except Exception as e:
    print(f"⚠️ Erreur bathymétrie : {e}. Contour ignoré.")
    bathy = None

# =============================================================================
# 3. FONCTION DE TRACÉ DÉDIÉE (SYMÉTRIE ET VIDAGE RAM)
# =============================================================================
def tracer_carte_courant(map_data, limite, titre, label_cbar, nom_sortie):
    projection = ccrs.PlateCarree()
    fig, ax = plt.subplots(figsize=(10, 8), subplot_kw={'projection': projection})
    ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=projection)
    
    # Habillage cartographique
    ax.set_facecolor('#EAECEE')
    ax.add_feature(cfeature.LAND.with_scale('10m'), facecolor='#D5D8DC', zorder=3)
    ax.add_feature(cfeature.COASTLINE.with_scale('10m'), edgecolor='black', linewidth=1.0, zorder=5)
    ax.add_feature(cfeature.BORDERS.with_scale('10m'), linestyle=':', edgecolor='gray', zorder=5)
    
    # 🔒 VERROU MATHÉMATIQUE DU ZÉRO
    norm = TwoSlopeNorm(vcenter=0., vmin=-limite, vmax=limite)
    
    # Fond coloré
    im = ax.pcolormesh(
        map_data.longitude, map_data.latitude, map_data.values, 
        cmap=cmap_courants, norm=norm, 
        shading='auto', transform=projection, zorder=1
    )
    
    # Bathymétrie
    if bathy is not None:
        ax.contour(bathy.longitude, bathy.latitude, bathy.values, levels=toutes_les_isobathes, colors='#34495E', linewidths=0.5, alpha=0.6, transform=projection, zorder=2)
        lignes_cles = ax.contour(bathy.longitude, bathy.latitude, bathy.values, levels=isobathes_avec_texte, colors='black', linewidths=0.8, transform=projection, zorder=2)
        textes = ax.clabel(lignes_cles, inline=True, fmt='%d m', fontsize=8, colors='black')
        for txt in textes: txt.set_weight('bold')
    
    # Grilles
    gl = ax.gridlines(draw_labels=True, linestyle=':', alpha=0.5, color='gray', zorder=6)
    gl.top_labels = False; gl.right_labels = False
    
    ax.set_title(titre, fontsize=12, weight='bold', pad=15)
    
    # ---------------------------------------------------------------------
    # 🎯 FORÇAGE DES EXTRÊMES SUR LA COLORBAR
    # ---------------------------------------------------------------------
    ticks_forcees = np.linspace(-limite, limite, 7)
    cbar = fig.colorbar(im, ax=ax, pad=0.03, shrink=0.8, orientation='vertical', ticks=ticks_forcees)
    
    # Écriture textuelle stricte avec 2 décimales
    cbar.ax.set_yticklabels([f"{val:.2f}" for val in ticks_forcees])
    
    # Extrêmes en gras
    labels_colorbar = cbar.ax.get_yticklabels()
    labels_colorbar[0].set_weight('bold')
    labels_colorbar[-1].set_weight('bold')
    
    cbar.set_label(label_cbar, fontsize=10, weight='bold', labelpad=10)
    
    plt.tight_layout()
    plt.savefig(nom_sortie, dpi=300, bbox_inches='tight')
    plt.close(fig) # Protection mémoire indispensable

# =============================================================================
# 4. BOUCLE DE GÉNÉRATION MASSIVE
# =============================================================================
print("\n=== DÉBUT DE LA GÉNÉRATION DES CARTES DE COURANTS ===")

for prof in profondeurs:
    print(f"\n🚀 Ouverture du dataset pour la profondeur : {prof}...")
    
    # Création des sous-dossiers UO et VO pour garder les choses bien rangées
    dossier_prof_uo = os.path.join(dossier_sortie_principal, f"{prof}/UO")
    dossier_prof_vo = os.path.join(dossier_sortie_principal, f"{prof}/VO")
    os.makedirs(dossier_prof_uo, exist_ok=True)
    os.makedirs(dossier_prof_vo, exist_ok=True)
    
    nom_fichier_data = os.path.join(dossier_travail, f"courants_totaux_{prof}_{annee_debut}_{annee_fin}.nc")
    
    if not os.path.exists(nom_fichier_data):
        print(f"⚠️ Fichier introuvable pour {prof}. Lance d'abord le script de génération.")
        continue
        
    ds_cur = xr.open_dataset(nom_fichier_data)
    
    lim_uo = limites_uo[prof]
    lim_vo = limites_vo[prof]
    titre_prof = "Mixed Layer Depth (MLD)" if prof == "MLD" else f"{prof}m" if prof != "0_494" else "Surface (0.494m)"
    
    for season in seasons:
        label_saison = {"Winter": "DJF", "Spring": "MAM", "Summer": "JJA", "Fall": "SON"}[season]
        
        for year in range(annee_debut, annee_fin + 1):
            try:
                data_uo = ds_cur['total_uo'].sel(season=season, year=year).load()
                data_vo = ds_cur['total_vo'].sel(season=season, year=year).load()
            except KeyError:
                continue

            # --- TRACÉ UO (Est/Ouest) ---
            titre_uo = f"Eastward Velocity (UO) : {season} ({label_saison}) {year}\nat {titre_prof}"
            label_cbar_uo = 'Velocity (m/s)\nBlue = West (Offshore) | Red = East (Towards Coast)'
            nom_out_uo = os.path.join(dossier_prof_uo, f"UO_{prof}_{season}_{year}.png")
            
            tracer_carte_courant(data_uo, lim_uo, titre_uo, label_cbar_uo, nom_out_uo)

            # --- TRACÉ VO (Nord/Sud) ---
            titre_vo = f"Northward Velocity (VO) : {season} ({label_saison}) {year}\nat {titre_prof}"
            label_cbar_vo = 'Velocity (m/s)\nBlue = South | Red = North'
            nom_out_vo = os.path.join(dossier_prof_vo, f"VO_{prof}_{season}_{year}.png")
            
            tracer_carte_courant(data_vo, lim_vo, titre_vo, label_cbar_vo, nom_out_vo)
            
        print(f"   -> Cartes {season} (UO et VO) générées pour la période {annee_debut}-{annee_fin}.")

    ds_cur.close()

print("\n" + "="*70 + "\n✅ SUCCÈS TOTAL : Tes cartes de courants sont prêtes et parfaitement symétriques !")
