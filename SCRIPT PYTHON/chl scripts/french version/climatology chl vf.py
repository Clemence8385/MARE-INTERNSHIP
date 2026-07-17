import xarray as xr
import copernicusmarine
import matplotlib.pyplot as plt
import numpy as np
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import os

# =============================================================================
# 1. CONNEXION À LA BATHYMÉTRIE
# =============================================================================
DATASET_id_bathy = "cmems_mod_ibi_phy_my_0.027deg-3D_static"
print("Connexion à Copernicus Marine (Bathymétrie)...")
ds_bathy = copernicusmarine.open_dataset(dataset_id=DATASET_id_bathy)

# =============================================================================
# 2. CONFIGURATION GÉNÉRALE
# =============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
annee_debut = 2000
annee_fin = 2024

lat_min, lat_max = 36.0, 44.5
lon_min, lon_max = -12.0, -8.0

# Extraction de la bathymétrie pour la zone
ds_b = ds_bathy.sel(latitude=slice(lat_min, lat_max), longitude=slice(lon_min, lon_max))
bathy = ds_b['deptho'].load()

# Toutes les profondeurs réunies
profondeurs = ["0_494", "MLD", "250", "400", "600"]
seasons_labels = {"Winter": "DJF", "Spring": "MAM", "Summer": "JJA", "Fall": "SON"}

# --- BORNES MANUELLES PAR PROFONDEUR (Fixes pour toutes les saisons) ---
# J'ai pris les extrêmes de tes anciens réglages saisonniers pour couvrir toute l'année
bornes_couleurs = {
    "0_494": (0.01, 1.30),
    "MLD":   (0.07, 1.30),
    "250":   (0.009, 0.035),
    "400":   (0.006, 0.025),
    "600":   (0.006, 0.025)
}

# Configuration esthétique
cmap = plt.cm.rainbow.copy() 
toutes_les_isobathes = [200, 300, 400, 500, 600, 700, 800, 900, 1000]
isobathes_avec_texte = [200, 400, 600, 1000] # Ajout des 400 et 600m demandés

# =============================================================================
# 3. BOUCLE DE TRACÉ DES CLIMATOLOGIES
# =============================================================================
print(f"\n=== GÉNÉRATION DES 20 CARTES AVEC COLORBAR FIXE PAR PROFONDEUR ===")

for prof in profondeurs:
    
    # 🛠️ GESTION DU NOM DE FICHIER ET DE VARIABLE (L'exception 250m)
    nom_fichier = f"moyennes_chl_{prof}_{annee_debut}_{annee_fin}.nc"
    var_name = 'mean_chl'
        
    nom_fichier_data = os.path.join(dossier_travail, nom_fichier)
    
    if not os.path.exists(nom_fichier_data):
        print(f"⚠️ Fichier introuvable, calcul ignoré pour : {nom_fichier_data}")
        continue
        
    print(f"\n🚀 Ouverture du dataset local : {nom_fichier_data}")
    ds_chl = xr.open_dataset(nom_fichier_data)
    
    # Récupération des bornes pour cette profondeur spécifique
    vmin_manuel, vmax_manuel = bornes_couleurs[prof]
    
    for season_name, label_saison in seasons_labels.items():
        print(f"  -> Tracé de la climatologie pour : {season_name}...")
        
        # Extraction et moyenne
        clim_chl = ds_chl[var_name].sel(season=season_name).mean(dim='year').load()
        
        # Configuration Cartopy
        projection_cartopy = ccrs.PlateCarree()
        fig, ax = plt.subplots(figsize=(10, 8), subplot_kw={'projection': projection_cartopy})
        ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=projection_cartopy)
        
        # Habillage de la carte
        ax.set_facecolor('#EAECEE') 
        ax.add_feature(cfeature.LAND.with_scale('10m'), facecolor='#D5D8DC', zorder=3)
        ax.add_feature(cfeature.COASTLINE.with_scale('10m'), edgecolor='black', linewidth=1.0, zorder=5)
        ax.add_feature(cfeature.BORDERS.with_scale('10m'), linestyle=':', edgecolor='gray', zorder=5)
        
        # 1. FOND COLORÉ
        im = ax.pcolormesh(
            clim_chl.longitude, clim_chl.latitude, clim_chl.values, 
            cmap=cmap, vmin=vmin_manuel, vmax=vmax_manuel, 
            shading='auto', transform=projection_cartopy, zorder=1
        )
        
        # 2. BATHYMÉTRIE
        ax.contour(bathy.longitude, bathy.latitude, bathy.values, levels=toutes_les_isobathes, colors='#34495E', linewidths=0.5, alpha=0.6, transform=projection_cartopy, zorder=2)
        lignes_cles = ax.contour(bathy.longitude, bathy.latitude, bathy.values, levels=isobathes_avec_texte, colors='black', linewidths=0.8, transform=projection_cartopy, zorder=2)
        textes = ax.clabel(lignes_cles, inline=True, fmt='%d m', fontsize=8, colors='black')
        for txt in textes: txt.set_weight('bold')
        
        # Grilles et étiquettes géographiques
        gl = ax.gridlines(draw_labels=True, linestyle=':', alpha=0.5, color='gray', zorder=6)
        gl.top_labels = False
        gl.right_labels = False
        gl.xlabel_style = {'size': 9}
        gl.ylabel_style = {'size': 9}
        
        titre_prof = "Mixed Layer Depth (MLD)" if prof == "MLD" else f"{prof}m" if prof != "0_494" else "Surface (0.494m)"
        titre_complet = f"Climatology of Chlorophyll-a : {season_name} ({label_saison})\n2000-2024 at {titre_prof}"
        ax.set_title(titre_complet, fontsize=12, weight='bold', pad=15)
        
        # ---------------------------------------------------------------------
        # 3. ÉCHELLE ET SAUVEGARDE
        # ---------------------------------------------------------------------
        ticks_forcees = np.linspace(vmin_manuel, vmax_manuel, 7)
        
        cbar = fig.colorbar(im, ax=ax, pad=0.03, shrink=0.8, orientation='vertical', ticks=ticks_forcees)
        cbar.set_label('Chlorophyll-a (mg/m³)', fontsize=10, weight='bold', labelpad=10)
        
        plt.tight_layout()
        nom_sortie = os.path.join(dossier_travail, f"Climatology_Chl_{prof}_{season_name}.png")
        plt.savefig(nom_sortie, dpi=300, bbox_inches='tight')
        plt.close(fig)
        
        print(f"   => Carte sauvegardée : Climatology_Chl_{prof}_{season_name}.png (Ticks: {list(np.round(ticks_forcees, 3))})")

    ds_chl.close()

print("\n" + "="*60 + "\n✅ Succès : Tes 20 cartes ont été générées proprement !")
