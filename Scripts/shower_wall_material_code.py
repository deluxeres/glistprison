"""Shared shader fragment: fixed-size tile projection with a separately positioned paint band."""
COLOR='''
float3 tileColor=Texture2DSample(ShowerTex,ShowerTexSampler,tileUV).rgb;
float3 tileLumWeights=float3(.299,.587,.114);
// Neutralize the source image's painted rows, retaining their wear and grout detail.
// This keeps the full-height tile grid; no upper-row repeats or vertical stretching.
float originalBand=1-smoothstep(.058,.064,abs(tileUV.y-.535));
float yellowHue=saturate((tileColor.g-tileColor.b*1.9)*30.0);
float3 neutralGrey=dot(tileColor,tileLumWeights)*float3(.86,.54,.35);
tileColor=lerp(tileColor,neutralGrey,originalBand*yellowHue);
// Move just the worn painted band to the common 120 cm height, 24 cm wide.
float paintBand=1-smoothstep(11.8,12.1,abs(P.z-120));
float2 paintUV=float2(tileUV.x,.535-(P.z-120)*(.118/24.0));
float3 paintColor=Texture2DSample(ShowerTex,ShowerTexSampler,paintUV).rgb;
tileColor=lerp(tileColor,paintColor,paintBand);
float tileLum=dot(tileColor,tileLumWeights);
float tileRough=clamp(.39+(tileLum-.22)*.28,.30,.55);
return lerp(float4(color,rough),float4(tileColor,tileRough),shower);
'''
