import os, shutil
from PIL import Image

ART = r"C:\Users\duynn\.gemini\antigravity\brain\8b8c8950-e2ba-4774-87bc-ac5dec622863"
WORK_IMGS = r"D:\Vibes\MMO\YT\vidgen\projects\yuzu\shorts\01-did-you-know-did-you-know-japan-puts-fruit-in-its-bat\work\imgs"
os.makedirs(WORK_IMGS, exist_ok=True)

mapping = {
    "s01a_bathtub_hook.jpg": "s01a_bathtub_hook_v3_1796382288513.jpg",
    "s01b_bathtub_wide.jpg": "s01b_bathtub_wide_1796382290543.jpg",
    "s02a_market_basket.jpg": "s02a_market_basket_v2_1796382264479.jpg",
    "s02c_scratch_peel.jpg": "s02c_scratch_peel_v2_1796382266161.jpg",
    "s03a_winter_home.jpg": "s03a_winter_home_1796382246440.jpg",
    "s03b_placing_yuzu.jpg": "s03b_placing_yuzu_1796382284473.jpg",
    "s04a_floating_whole.jpg": "s04a_floating_whole_v2_1796382265300.jpg",
    "s04b_drop_splash.jpg": "yuzu_bath_splash_1796382356989.jpg",
    "s05a_steam_aroma.jpg": "yuzu_bath_steam_closeup_1796382372918.jpg",
    "s05b_peaceful_onsen.jpg": "japanese_yuzu_hinoki_onsen_1796382386251.jpg",
    "s06a_peel_macro.jpg": "yuzu_macro_oil_mist_seamless_1796382401953.jpg",
    "s06b_grating_zest.jpg": "s06b_grating_zest_1796382304188.jpg",
    "s07b_chef_seafood.jpg": "s07b_chef_seafood_1796382304125.jpg",
    "s07c_hero_finale.jpg": "s07c_hero_finale_v3_1796382339814.jpg",
}

for dst_name, src_name in mapping.items():
    src = os.path.join(ART, src_name)
    dst = os.path.join(WORK_IMGS, dst_name)
    shutil.copy2(src, dst)
    with Image.open(dst) as im:
        print(f"{dst_name}: {im.size} ({im.mode})")
