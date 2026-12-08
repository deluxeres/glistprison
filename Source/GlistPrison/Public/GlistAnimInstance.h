#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "GlistAnimInstance.generated.h"

/** Values are derived on each machine from replicated movement, not an editor tick. */
UCLASS(Blueprintable, BlueprintType)
class GLISTPRISON_API UGlistAnimInstance : public UAnimInstance
{
    GENERATED_BODY()
public:
    virtual void NativeInitializeAnimation() override;
    virtual void NativeUpdateAnimation(float Dt) override;
    UPROPERTY(BlueprintReadOnly, Category="Glist|Locomotion") float Speed = 0.f;
    UPROPERTY(BlueprintReadOnly, Category="Glist|Locomotion") float ForwardSpeed = 0.f;
    UPROPERTY(BlueprintReadOnly, Category="Glist|Locomotion") float RightSpeed = 0.f;
    UPROPERTY(BlueprintReadOnly, Category="Glist|Locomotion") float PlaybackRate = 1.f;
    UPROPERTY(BlueprintReadOnly, Category="Glist|State") bool bGround = true;
    UPROPERTY(BlueprintReadOnly, Category="Glist|State") bool bRising = false;
    UPROPERTY(BlueprintReadOnly, Category="Glist|State") bool bJumpForward = false;
    UPROPERTY(BlueprintReadOnly, Category="Glist|State") bool bJumpBackward = false;
    UPROPERTY(BlueprintReadOnly, Category="Glist|State") bool bFalling = false;
    UPROPERTY(BlueprintReadOnly, Category="Glist|State") bool bLanding = false;
    UPROPERTY(BlueprintReadOnly, Category="Glist|State") bool bTurnLeft = false;
    UPROPERTY(BlueprintReadOnly, Category="Glist|State") bool bTurnRight = false;
    UPROPERTY(BlueprintReadOnly, Category="Glist|State") bool bBackJump = false;
    UPROPERTY(BlueprintReadOnly, Category="Glist|Procedural") FRotator PelvisRotation;
    UPROPERTY(BlueprintReadOnly, Category="Glist|Procedural") FVector PelvisTranslation;
    UPROPERTY(BlueprintReadOnly, Category="Glist|Procedural") FRotator SpineRotation;
    UPROPERTY(BlueprintReadOnly, Category="Glist|Procedural") FRotator Spine1Rotation;
    UPROPERTY(BlueprintReadOnly, Category="Glist|Procedural") FRotator Spine2Rotation;
    UPROPERTY(BlueprintReadOnly, Category="Glist|Procedural") FRotator NeckRotation;
    UPROPERTY(BlueprintReadOnly, Category="Glist|Procedural") FRotator HeadRotation;
    UPROPERTY(BlueprintReadOnly, Category="Glist|IK") FVector LeftFootTarget;
    UPROPERTY(BlueprintReadOnly, Category="Glist|IK") FVector RightFootTarget;
    UPROPERTY(BlueprintReadOnly, Category="Glist|IK") FVector LeftKneeTarget;
    UPROPERTY(BlueprintReadOnly, Category="Glist|IK") FVector RightKneeTarget;
    UPROPERTY(BlueprintReadOnly, Category="Glist|IK") FRotator LeftFootRotation;
    UPROPERTY(BlueprintReadOnly, Category="Glist|IK") FRotator RightFootRotation;
    UPROPERTY(BlueprintReadOnly, Category="Glist|IK") float LeftIKAlpha = 0.f;
    UPROPERTY(BlueprintReadOnly, Category="Glist|IK") float RightIKAlpha = 0.f;
    UPROPERTY(EditDefaultsOnly, Category="Glist|IK") float SoleHeight = 8.f;
    UPROPERTY(EditDefaultsOnly, Category="Glist|IK") bool bEnableFootIK = true;
    UPROPERTY(EditDefaultsOnly, Category="Glist|Procedural") float MaxLeanDegrees = 8.f;
    UPROPERTY(EditDefaultsOnly, Category="Glist|Procedural") float MaxAimYaw = 70.f;
    UFUNCTION(BlueprintPure, Category="Glist|Debug") FString LocomotionSummary() const;
private:
    struct FFootState { bool bLocked=false; FVector LockedPosition=FVector::ZeroVector; float Alpha=0.f; };
    FFootState Feet[2];
    FVector PreviousVelocity = FVector::ZeroVector;
    FVector PreviousLocation = FVector::ZeroVector;
    bool bHadAir = false;
    bool bInitialized = false;
    float LandingTime = 0.f;
    float LeanForward = 0.f, LeanRight = 0.f, AimYaw = 0.f, AimPitch = 0.f, OrientationYaw = 0.f;
    float PelvisOffset = 0.f;
};
