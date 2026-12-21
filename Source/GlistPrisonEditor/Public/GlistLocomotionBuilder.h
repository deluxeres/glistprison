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
    static FString BuildInmateLocomotion(USkeletalMesh* Mesh, const TMap<FName,UAnimSequence*>& Clips, const FString& Destination, bool bCreatePawnAssets=true);
    UFUNCTION(BlueprintCallable, Category="Glist|Editor")
    static FString UpgradeFootPlacement(const FString& AnimBlueprintPath);
    UFUNCTION(BlueprintCallable, Category="Glist|Editor")
    static FString AddPullUpAnimation(const FString& AnimBlueprintPath, UAnimSequence* Hang);
    UFUNCTION(BlueprintCallable, Category="Glist|Editor")
    static FString BuildDoraLocomotion(USkeletalMesh* Mesh,UAnimSequence* Idle,UAnimSequence* Walk,UAnimSequence* Run,const FString& Destination);
    UFUNCTION(BlueprintCallable, Category="Glist|Editor")
    static FString TuneInmateGait(const FString& BlendSpacePath,float WalkSpeed=120.f,float SprintSpeed=280.f,float WalkRate=1.f,float RunRate=1.f);
    UFUNCTION(BlueprintCallable, Category="Glist|Editor")
    static FString AddInmateCrouch(const FString& AnimBlueprintPath,const TMap<FName,UAnimSequence*>& Clips,const FString& Destination,float CrouchSpeed=45.f);
    UFUNCTION(BlueprintCallable, Category="Glist|Editor")
    static FString UpdateMischiefOwnMotions(const FString& AnimBlueprintPath,const TMap<FName,UAnimSequence*>& Clips,const FString& Destination);
    UFUNCTION(BlueprintCallable, Category="Glist|Editor")
    static FString AllowCrouchTransitionJumps(const FString& AnimBlueprintPath);
    UFUNCTION(BlueprintCallable, Category="Glist|Editor")
    static FString UpdateLandingRecovery(const FString& AnimBlueprintPath, const FString& GaitPath, const FString& CrouchPath, float WalkSpeed, float SprintSpeed, float CrouchSpeed);
};
