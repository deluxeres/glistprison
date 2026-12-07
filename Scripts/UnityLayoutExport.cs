// Copy into an isolated Unity checkout's Assets/Editor; do not install in the live project.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;

public static class UnityLayoutExport
{
    static string Output => Environment.GetEnvironmentVariable("GLIST_UNREAL_OUTPUT") ?? throw new InvalidOperationException("Set GLIST_UNREAL_OUTPUT to the destination Unreal SourceAssets directory.");
    [Serializable] public class Data { public List<Geometry> meshes=new();public List<Surface> materials=new();public List<Piece> actors=new();public List<Lamp> lights=new();public float[] spawn; }
    [Serializable] public class Geometry { public int id;public string name;public Vector3[] vertices;public Vector3[] normals;public Vector2[] uv;public List<Indices> sections=new(); }
    [Serializable] public class Indices {public int[] triangles;}
    [Serializable] public class Surface {public int id;public string name,shader,albedo,normal,roughness,packed;public Color color,emission;public float metallic,smoothness,meters;}
    [Serializable] public class Piece {public string name,path;public int mesh;public int[] materials;public float[] position,rotation,scale;public bool collision;}
    [Serializable] public class Lamp {public string name,type;public float[] position,direction;public Color color;public float intensity,range,angle,inner,temperature;public bool shadows,useTemperature;}
    public static void Run()
    {
        Directory.CreateDirectory(Output);
        EditorSceneManager.OpenScene("Assets/_Project/Scenes/PrisonLayout.unity");
        EditorApplication.playModeStateChanged+=Changed;
        EditorApplication.isPlaying=true;
    }
    static int frames;
    static void Changed(PlayModeStateChange state){if(state==PlayModeStateChange.EnteredPlayMode)EditorApplication.update+=Tick;}
    static void Tick()
    {
        if(!EditorApplication.isPlaying||++frames<45)return;
        EditorApplication.update-=Tick;
        try{Export();EditorApplication.Exit(0);}catch(Exception e){Debug.LogException(e);EditorApplication.Exit(1);}
    }
    static float[] V(Vector3 v)=>new[]{v.z*100,v.x*100,v.y*100};
    static string Copy(Texture t){var p=AssetDatabase.GetAssetPath(t);if(string.IsNullOrEmpty(p)||!File.Exists(p)||!p.EndsWith(".png"))return "";var name=Path.GetFileName(p);File.Copy(p,Output+"/"+name,true);return name;}
    static void Export()
    {
        var d=new Data();var meshes=new Dictionary<Mesh,int>();var mats=new Dictionary<Material,int>();
        foreach(var r in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
        {
            if(!r.enabled||!r.gameObject.activeInHierarchy||r.GetComponentInParent<Canvas>()||r.name.Contains("Haze"))continue;
            var lod=r.GetComponentInParent<LODGroup>();
            if(lod&&lod.GetLODs().Length>0&&!lod.GetLODs()[0].renderers.Contains(r))continue;
            var f=r.GetComponent<MeshFilter>();if(!f||!f.sharedMesh)continue;
            if(r.GetComponentInParent<GlistPrison.Player.FirstPersonController>())continue;
            var mesh=f.sharedMesh;
            if(!meshes.ContainsKey(mesh))
            {
                int id=meshes.Count;meshes.Add(mesh,id);
                d.meshes.Add(new Geometry{id=id,name=mesh.name,vertices=mesh.vertices,normals=mesh.normals,uv=mesh.uv,sections=Enumerable.Range(0,mesh.subMeshCount).Select(i=>new Indices{triangles=mesh.GetTriangles(i)}).ToList()});
            }
            foreach(var m in r.sharedMaterials)if(m&&!mats.ContainsKey(m))
            {
                int id=mats.Count;mats.Add(m,id);
                Color C(string p,Color fallback)=>m.HasProperty(p)?m.GetColor(p):fallback;
                float F(string p,float fallback)=>m.HasProperty(p)?m.GetFloat(p):fallback;
                Texture T(string p)=>m.HasProperty(p)?m.GetTexture(p):null;
                d.materials.Add(new Surface{id=id,name=m.name,shader=m.shader.name,color=C("_BaseColor",C("_Color",Color.white)),emission=C("_EmissionColor",Color.black),metallic=F("_Metallic",0),smoothness=F("_Smoothness",.3f),meters=F("_MetersPerRepeat",2),albedo=Copy(T("_BaseMap")),normal=Copy(T("_NormalMap")??T("_BumpMap")),roughness=Copy(T("_RoughnessMap")),packed=Copy(T("_MetallicSmoothnessMap"))});
            }
            var q=r.transform.rotation;var s=r.transform.lossyScale;
            string path=r.name;for(var p=r.transform.parent;p;p=p.parent)path=p.name+"/"+path;
            d.actors.Add(new Piece{name=r.name,path=path,mesh=meshes[mesh],materials=r.sharedMaterials.Select(m=>m?mats[m]:-1).ToArray(),position=V(r.transform.position),rotation=new[]{q.z,q.x,q.y,q.w},scale=new[]{s.z,s.x,s.y},collision=r.GetComponents<Collider>().Any(c=>c.enabled&&!c.isTrigger)});
        }
        foreach(var l in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None))
        {
            if(!l.enabled||!l.gameObject.activeInHierarchy||l.type==LightType.Directional||l.name.Contains("Neutral GI")||l.name.Contains("bounce")||l.name.Contains("Soft Fill"))continue;
            d.lights.Add(new Lamp{name=l.name,type=l.type.ToString(),position=V(l.transform.position),direction=V(l.transform.forward),color=l.color,intensity=l.intensity,range=l.range*100,angle=l.spotAngle,inner=l.innerSpotAngle,temperature=l.colorTemperature,useTemperature=l.useColorTemperature,shadows=l.shadows!=LightShadows.None});
        }
        d.spawn=V(new Vector3(-18.3f,1.65f,17));
        File.WriteAllText(Output+"/layout.json",JsonUtility.ToJson(d));
        Debug.Log($"GLIST_UNREAL_EXPORT: {d.actors.Count} actors, {d.meshes.Count} meshes, {d.materials.Count} materials, {d.lights.Count} lights");
    }
}
