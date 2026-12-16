using UnrealBuildTool;
public class GlistPrisonEditor : ModuleRules
{
    public GlistPrisonEditor(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "GlistPrison", "Landscape", "PCG" });
        PrivateDependencyModuleNames.AddRange(new[] { "UnrealEd", "LevelEditor", "Slate", "SlateCore", "InputCore", "AnimGraph", "BlueprintGraph", "KismetCompiler", "AnimationBlueprintLibrary", "AnimationCore", "AnimGraphRuntime", "AssetRegistry" });
    }
}
