using UnrealBuildTool;
public class GlistPrisonEditor : ModuleRules
{
    public GlistPrisonEditor(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "GlistPrison" });
        PrivateDependencyModuleNames.AddRange(new[] { "UnrealEd", "AnimGraph", "BlueprintGraph", "KismetCompiler", "AnimationBlueprintLibrary", "AnimationCore", "AnimGraphRuntime", "AssetRegistry" });
    }
}
