#include "GlistGameplaySettings.h"
UGlistGameplaySettings* UGlistGameplaySettings::Get()
{
 auto* S=GetMutableDefault<UGlistGameplaySettings>();
 S->Language=FMath::Clamp(S->Language,0,6);S->SubtitleSize=FMath::Clamp(S->SubtitleSize,0,2);
 S->FieldOfView=FMath::IsFinite(S->FieldOfView)?FMath::Clamp(S->FieldOfView,70.f,110.f):90.f;
 return S;
}
void UGlistGameplaySettings::ResetGameplay()
{
 Language=1;bSubtitles=true;SubtitleSize=1;bTutorials=true;bHUD=true;bCrosshair=true;FieldOfView=90.f;bCameraShake=true;
 SaveConfig();
}
