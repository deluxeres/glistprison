using UnrealBuildTool;
public class GlistPrisonTarget : TargetRules
{
    public GlistPrisonTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("GlistPrison");
    }
}
