#include "GlistGameplaySettings.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundClass.h"
#include "Sound/SoundMix.h"
UGlistGameplaySettings* UGlistGameplaySettings::Get()
{
 auto* S=GetMutableDefault<UGlistGameplaySettings>();
 S->Language=FMath::Clamp(S->Language,0,6);S->SubtitleSize=FMath::Clamp(S->SubtitleSize,0,2);
 S->FieldOfView=FMath::IsFinite(S->FieldOfView)?FMath::Clamp(S->FieldOfView,70.f,110.f):90.f;
 S->MusicVolume=FMath::IsFinite(S->MusicVolume)?FMath::Clamp(S->MusicVolume,0.f,1.f):.3f;
 S->EffectsVolume=FMath::IsFinite(S->EffectsVolume)?FMath::Clamp(S->EffectsVolume,0.f,1.f):.3f;
 return S;
}
USoundClass* UGlistGameplaySettings::GetMusicSoundClass()
{
 if(!MusicClass)MusicClass=LoadObject<USoundClass>(nullptr,TEXT("/Game/Prison/Audio/Settings/SC_Music.SC_Music"));
 return MusicClass;
}
void UGlistGameplaySettings::ApplyAudio(const UObject* WorldContext)
{
 if(!EffectsClass)EffectsClass=LoadObject<USoundClass>(nullptr,TEXT("/Game/Prison/Audio/Settings/SC_Effects.SC_Effects"));
 if(!AudioMix)AudioMix=LoadObject<USoundMix>(nullptr,TEXT("/Game/Prison/Audio/Settings/SM_UserAudio.SM_UserAudio"));
 if(!AudioMix||!EffectsClass||!GetMusicSoundClass())return;
 // Preserve today's authored loudness at 30%; 100% leaves room to turn it up.
 UGameplayStatics::SetSoundMixClassOverride(WorldContext,AudioMix,MusicClass,MusicVolume/.3f,1.f,.08f,true);
 UGameplayStatics::SetSoundMixClassOverride(WorldContext,AudioMix,EffectsClass,EffectsVolume/.3f,1.f,.08f,true);
 UGameplayStatics::SetBaseSoundMix(WorldContext,AudioMix);
}
void UGlistGameplaySettings::ResetAudio()
{
 MusicVolume=.3f;EffectsVolume=.3f;SaveConfig();
}
void UGlistGameplaySettings::ResetGameplay()
{
 Language=1;bSubtitles=true;SubtitleSize=1;bTutorials=true;bHUD=true;bCrosshair=true;FieldOfView=90.f;bCameraShake=true;
 SaveConfig();
}
