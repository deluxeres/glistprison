#pragma once
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "GlistGameplaySettings.generated.h"

/** Local preferences, written to Saved/Config, never to the level or replicated game state. */
UCLASS(Config=GameUserSettings)
class GLISTPRISON_API UGlistGameplaySettings : public UObject
{
 GENERATED_BODY()
public:
 static UGlistGameplaySettings* Get();
 void ResetGameplay();
 UPROPERTY(Config) int32 Language=1;
 UPROPERTY(Config) bool bSubtitles=true;
 UPROPERTY(Config) int32 SubtitleSize=1;
 UPROPERTY(Config) bool bTutorials=true;
 UPROPERTY(Config) bool bHUD=true;
 UPROPERTY(Config) bool bCrosshair=true;
 UPROPERTY(Config) float FieldOfView=90.f;
 UPROPERTY(Config) bool bCameraShake=true;
};
