using UnrealBuildTool;
public class GlistPrisonEditorTarget : TargetRules
{
    public GlistPrisonEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.AddRange(new[] { "GlistPrison", "GlistPrisonEditor" });
    }
}
