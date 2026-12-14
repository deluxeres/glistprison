#pragma once
#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
class AGlistCharacter;
class UTexture2D;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class SWidget;
TSharedRef<SWidget> MakeGlistSettingsPanel(AGlistCharacter* Owner,UTexture2D* Texture,UMaterialInterface* Material,
 const FSlateBrush& Highlight,TArray<TObjectPtr<UMaterialInstanceDynamic>>& Resources,FSimpleDelegate Back);
