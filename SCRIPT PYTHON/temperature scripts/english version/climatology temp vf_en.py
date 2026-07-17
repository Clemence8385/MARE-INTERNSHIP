import xarray as xr
import copernicusmarine
import matplotlib.pyplot as plt
import numpy as np
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import os

# ===============================================================================
# 1. GENERAL CONFIGURATION AND PATHS
# ===============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"
dossier_sortie = os.path.join(dossier_travail, "Cartes_Climatologie_Temp")
os.makedirs(dossier_sortie, exist_ok=True)

annee_debut = 2000
annee_fin = 2024

profondeurs = ["0_494", "MLD", "250", "400", "600"]
seasons_labels = {"Winter": "DJF", "Spring": "MAM", "Summer": "JJA", "Fall": "SON"}

# ===============================================================================
# 🎛️ FIXED TERMINALS BY DEPTH (COMMON TO ALL 4 SEASONS)
# I took the absolute extremes of your old codes.
# The scale will be exactly the same all year round for a given depth.
# ===============================================================================
bornes_temp = {
    "0_494": (12.58, 22.5),
    "MLD":   (12.58, 22.5), # Adjusts if the MLD is different from the global area
    "250":   (11.8, 13.7),
    "400":   (11, 13),
    "600":   (10.7, 13.6)
}

# ===============================================================================
# 2. LOADING THE BATHYMETRY
# ===============================================================================
print("Connexion à Copernicus Marine (Bathymétrie)...")
DATASET_id_bathy = "cmems_mod_ibi_phy_my_0.027deg-3D_static"
try:
    ds_bathy = copernicusmarine.open_dataset(dataset_id=DATASET_id_bathy)
    lat_min, lat_max = 36.0, 44.5
    lon_min, lon_max = -12.0, -8.0
    ds_b = ds_bathy.sel(latitude=slice(lat_min, lat_max), longitude=slice(lon_min, lon_max))
    bathy = ds_b['deptho'].load()
    toutes_les_isobathes = [200, 300, 400, 500, 600, 700, 800, 900, 1000]
    isobathes_avec_texte = [200, 400, 600, 1000]
except Exception as e:
    print(f"⚠️ Erreur bathymétrie : {e}. Contour ignoré.")
    bathy = None

cmap_temp = plt.cm.rainbow.copy() 

# ===============================================================================
# 3. CLIMATOLOGY TRACKING LOOP
# ===============================================================================
print(f"\n=== GÉNÉRATION DES CARTES TEMPÉRATURE (ÉCHELLES FIXES, 7 TICKS) ===")

for prof in profondeurs:
    print(f"\n🚀 TRAITEMENT DE LA PROFONDEUR : {prof}")
    
    # Construction of the file name (we try to manage possible naming exceptions)
    nom_fichier_data = os.path.join(dossier_travail, f"moyennes_temp_{prof}_{annee_debut}_{annee_fin}.nc")
           
    ds_temp = xr.open_dataset(nom_fichier_data)
    
    # Intelligent variable identification (mean_thetao or thetao)
    var_name = 'mean_thetao'
    
    # Retrieving the single limit for this depth
    vmin_manuel, vmax_manuel = bornes_temp[prof]
    
    for season_name, label_saison in seasons_labels.items():
        print(f"  -> Tracé de la climatologie pour : {season_name}...")
        
        # 1. Extraction and Average
        clim_temp = ds_temp[var_name].sel(season=season_name).mean(dim='year').load()
        
        # Cartopy setup
        projection_cartopy = ccrs.PlateCarree()
        fig, ax = plt.subplots(figsize=(10, 8), subplot_kw={'projection': projection_cartopy})
        ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=projection_cartopy)
        
        # Base and ribs
        ax.set_facecolor('# EAECEE')
        ax.add_feature(cfeature.LAND.with_scale('10m'), facecolor='# D5D8DC', zorder=3)
        ax.add_feature(cfeature.COASTLINE.with_scale('10m'), edgecolor='black', linewidth=1.0, zorder=5)
        ax.add_feature(cfeature.BORDERS.with_scale('10m'), linestyle=':', edgecolor='gray', zorder=5)
        
        # 2. COLORED BACKGROUND TEMPERATURE
        im = ax.pcolormesh(
            clim_temp.longitude, clim_temp.latitude, clim_temp.values, 
            cmap=cmap_temp, vmin=vmin_manuel, vmax=vmax_manuel, 
            shading='auto', transform=projection_cartopy, zorder=1
        )
        
        # 3. BATHYMETRY
        if bathy is not None:
            ax.contour(bathy.longitude, bathy.latitude, bathy.values, levels=toutes_les_isobathes, colors='# 34495E', linewidths=0.5, alpha=0.6, transform=projection_cartopy, zorder=2)
            lignes_cles = ax.contour(bathy.longitude, bathy.latitude, bathy.values, levels=isobathes_avec_texte, colors='black', linewidths=0.8, transform=projection_cartopy, zorder=2)
            textes = ax.clabel(lignes_cles, inline=True, fmt='%d m', fontsize=8, colors='black')
            for txt in textes: txt.set_weight('bold')
        
        # Geographic grids and labels
        gl = ax.gridlines(draw_labels=True, linestyle=':', alpha=0.5, color='gray', zorder=6)
        gl.top_labels = False; gl.right_labels = False
        gl.xlabel_style = {'size': 9}
        gl.ylabel_style = {'size': 9}
        
        # Dynamic title
        titre_prof = "Mixed Layer Depth (MLD)" if prof == "MLD" else f"{prof}m" if prof != "0_494" else "Surface (0.494m)"
        titre_complet = f"Climatology of Potential Temperature : {season_name} ({label_saison})\n2000-2024 at {titre_prof}"
        ax.set_title(titre_complet, fontsize=12, weight='bold', pad=15)
        
        # --------------------------------------------------------------------------------
        # 🎯 FORCES THE CALCULATION OF THE EXTREMES (7 VALUES IN TOTAL ON THE BAR)
        # --------------------------------------------------------------------------------
        ticks_forcees = np.linspace(vmin_manuel, vmax_manuel, 7)
        
        cbar = fig.colorbar(im, ax=ax, pad=0.03, shrink=0.8, orientation='vertical', ticks=ticks_forcees)
        cbar.set_label('Potential Temperature (°C)', fontsize=10, weight='bold', labelpad=10)
        
        # Backup
        plt.tight_layout()
        nom_sortie = os.path.join(dossier_sortie, f"Climatology_Temp_{prof}_{season_name}.png")
        plt.savefig(nom_sortie, dpi=300, bbox_inches='tight')
        plt.close(fig)
        
        print(f"   => Carte sauvegardée : Climatology_Temp_{prof}_{season_name}.png (Ticks: {list(np.round(ticks_forcees, 2))})")

    ds_temp.close()

print("\n" + "="*70 + "\n✅ Succès : Toutes tes cartes de température sont générées proprement !")
