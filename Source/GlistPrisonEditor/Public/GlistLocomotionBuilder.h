#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GlistLocomotionBuilder.generated.h"
class USkeletalMesh;
class UAnimSequence;

/** Editor-only authoring: builds real cooked assets, never changes an open world. */
UCLASS()
class GLISTPRISONEDITOR_API UGlistLocomotionBuilder : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="Glist|Editor")
    static FString BuildInmateLocomotion(USkeletalMesh* Mesh, const TMap<FName,UAnimSequence*>& Clips, const FString& Destination);
    UFUNCTION(BlueprintCallable, Category="Glist|Editor")
    static FString UpgradeFootPlacement(const FString& AnimBlueprintPath);
    UFUNCTION(BlueprintCallable, Category="Glist|Editor")
    static FString BuildDoraLocomotion(USkeletalMesh* Mesh,UAnimSequence* Idle,UAnimSequence* Walk,UAnimSequence* Run,const FString& Destination);
};
