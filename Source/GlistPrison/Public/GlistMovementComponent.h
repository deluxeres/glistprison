#pragma once
#include "CoreMinimal.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GlistMovementComponent.generated.h"

/** Sprint travels in the saved-move flags, including resimulation after corrections. */
UCLASS()
class GLISTPRISON_API UGlistMovementComponent : public UCharacterMovementComponent
{
    GENERATED_BODY()
public:
    UGlistMovementComponent();
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glist|Movement") float WalkSpeed = 120.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glist|Movement") float SprintSpeed = 280.f;
    // Apply travel-speed adjustments without changing authored animation rates or Blueprint defaults.
    static constexpr float TravelSpeedScale = 1.15f;
    float GetWalkSpeed() const { return WalkSpeed*1.15f*TravelSpeedScale; }
    float GetSprintSpeed() const { return SprintSpeed*1.2f*TravelSpeedScale; }
    float GetCrouchSpeed() const { return MaxWalkSpeedCrouched*TravelSpeedScale; }
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glist|Movement",meta=(ClampMin="100")) float WalkAcceleration=700.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Glist|Movement",meta=(ClampMin="100")) float SprintAcceleration=1000.f;
    void SettleInitialFloor();
    UPROPERTY(BlueprintReadOnly, Category="Glist|Movement") bool bSprintRequested = false;
    // Physics-step state; replaying old moves must not overwrite the owner's camera choice.
    bool bThirdPersonFacing = false;
    virtual float GetMaxSpeed() const override;
    virtual float GetMaxAcceleration() const override;
    virtual void PhysicsRotation(float Dt) override;
    virtual void UpdateFromCompressedFlags(uint8 Flags) override;
    virtual FNetworkPredictionData_Client* GetPredictionData_Client() const override;
};
