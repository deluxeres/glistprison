TEX MACHINA — Texture Automation Toolkit  
Version: UE 5.4+  
Author: Robotfist

---

Overview  
TEX MACHINA is a modular, Blueprint-only toolkit for automating texture workflows in Unreal Engine. It supports spawning customizable flipbooks, decals, spider webs, and planes — all driven by editor-only logic for rapid iteration and genre-specific FX.

---

Setup Instructions  
1. Open the project in Unreal Engine 5.4+  
2. Navigate to Content/TEX_MACHINA/TOOLS/  
3. Open EUW_BP_TEX_MACHINA  
4. Click “Run” to launch the Editor Utility Widget  
5. Use the dropdowns and buttons to spawn spider webs, decals, flipbooks, and planes

---

Texture Naming Conventions  
To auto-detect textures exported from Substance Painter, use the following substrings:

- `base`, `diff`, or `albedo` → BaseColor  
- `normal` → Normal  
- `orm`, `occlusionroughnessmetallic`, or `occlusion` + `roughness` → ORM  
- `emiss` → Emissive (optional)

Example:  
`MyAsset_BaseColor`, `MyAsset_Normal`, `MyAsset_ORM`, `MyAsset_Emissive`

---

Demo Maps  
Three sample levels are included in:  
Content/TEX_MACHINA/Demo/Maps/

- Decal_Demo  
- Flipbook_Demo  
- SpiderWeb_Demo

These maps showcase FX examples using flipbooks, decals, and spiderweb overlays.  
All demo assets are isolated in Demo/Assets/.

---

Folder Overview  
The toolkit is organized for clarity and modularity:

- `Decals/` — Decal materials and textures  
- `Flipbooks/` — Flipbook textures, meshes, and functions  
- `Spider_Webs/` — Spider web FX with materials, textures, and mesh  
- `Plane/` — Plane-based overlays  
- `Textures/` — Shared textures and logos  
- `TOOLS/` — Editor Utility Widget (EUW_BP_TEX_MACHINA)  
- `Demo/` — Showcase maps and assets

Each FX type is isolated for batching, reuse, and genre-specific customization.

---

Technical Notes  
- Shader Model 6 (SM6) is enabled  
- Nanite is disabled on all meshes  
- No runtime dependencies — Editor-only Blueprint logic  
- Compatible with UE 5.4 and above

---

Documentation  
A tutorial video is linked in the product listing.  
It demonstrates setup, usage, and Material spawning.

---

Contact  
For support or feedback, reach out to my Youtube channel Robotfist: https://www.youtube.com/@robotfist1 


