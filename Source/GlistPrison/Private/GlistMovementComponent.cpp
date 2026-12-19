#include "GlistMovementComponent.h"
#include "GlistCharacter.h"
#include "GameFramework/Character.h"
#include "Components/CapsuleComponent.h"

namespace
{
class FSavedMove_Glist final : public FSavedMove_Character
{
public:
    using Super = FSavedMove_Character;
    bool bSavedSprint = false;
    bool bSavedThirdPerson = false;
    bool bSavedTurning = false;
    float SavedTurnTarget=0.f, SavedTurnDirection=0.f;
    virtual void Clear() override { Super::Clear(); bSavedSprint = false; bSavedThirdPerson=false; bSavedTurning=false; SavedTurnTarget=SavedTurnDirection=0.f; }
    virtual uint8 GetCompressedFlags() const override { return Super::GetCompressedFlags() | (bSavedSprint ? FLAG_Custom_0 : 0) | (bSavedThirdPerson ? FLAG_Custom_1 : 0); }
    virtual bool CanCombineWith(const FSavedMovePtr& Other, ACharacter* Character, float MaxDelta) const override
    {
        return bSavedThirdPerson == static_cast<const FSavedMove_Glist*>(Other.Get())->bSavedThirdPerson && !bSavedTurning && !static_cast<const FSavedMove_Glist*>(Other.Get())->bSavedTurning && bSavedSprint == static_cast<const FSavedMove_Glist*>(Other.Get())->bSavedSprint && Super::CanCombineWith(Other, Character, MaxDelta);
    }
    virtual void SetMoveFor(ACharacter* Character, float Dt, FVector const& Accel, FNetworkPredictionData_Client_Character& Data) override
    {
        Super::SetMoveFor(Character, Dt, Accel, Data);
        bSavedSprint = CastChecked<UGlistMovementComponent>(Character->GetCharacterMovement())->bSprintRequested;
        if (const auto* G=Cast<AGlistCharacter>(Character)) { bSavedThirdPerson=!G->bFirstPerson; bSavedTurning=G->bBodyTurning; SavedTurnTarget=G->GetBodyTurnTarget(); SavedTurnDirection=G->TurnDirection; }
    }
    virtual void PrepMoveFor(ACharacter* Character) override
    {
        Super::PrepMoveFor(Character);
        CastChecked<UGlistMovementComponent>(Character->GetCharacterMovement())->bSprintRequested = bSavedSprint;
        CastChecked<UGlistMovementComponent>(Character->GetCharacterMovement())->bThirdPersonFacing = bSavedThirdPerson;
        if (auto* G=Cast<AGlistCharacter>(Character)) G->RestoreBodyTurn(bSavedTurning,SavedTurnTarget,SavedTurnDirection);
    }
};
class FPrediction_Glist final : public FNetworkPredictionData_Client_Character
{
public:
    explicit FPrediction_Glist(const UCharacterMovementComponent& Move) : FNetworkPredictionData_Client_Character(Move) {}
    virtual FSavedMovePtr AllocateNewMove() override { return FSavedMovePtr(new FSavedMove_Glist()); }
};
}

UGlistMovementComponent::UGlistMovementComponent()
{
    MaxAcceleration = WalkAcceleration;
    GroundFriction = 4.f;
    BrakingFriction = 3.5f;
    BrakingFrictionFactor = 1.f;
    bUseSeparateBrakingFriction = true;
    BrakingDecelerationWalking = 650.f;
    BrakingSubStepTime = 1.f/60.f;
    MaxWalkSpeed = GetWalkSpeed();
    MaxWalkSpeedCrouched = 45.f;
    SetCrouchedHalfHeight(70.f);
    GetNavAgentPropertiesRef().bCanCrouch=true;
    MaxStepHeight = 40.f;
    JumpZVelocity = 420.f;
    GravityScale = 1.15f;
    AirControl = .2f;
    bOrientRotationToMovement = false;
    bUseControllerDesiredRotation = false;
    bUseFlatBaseForFloorChecks = true;
    NetworkSmoothingMode = ENetworkSmoothingMode::Exponential;
}
float UGlistMovementComponent::GetMaxSpeed() const
{
    if (IsCrouching()) return MaxWalkSpeedCrouched;
    if (MovementMode != MOVE_Walking && MovementMode != MOVE_Falling) return Super::GetMaxSpeed();
    const FVector Intent = Acceleration.IsNearlyZero() ? Velocity : Acceleration;
    const bool bBackward = CharacterOwner && FVector::DotProduct(Intent.GetSafeNormal2D(), CharacterOwner->GetActorForwardVector()) < -.5f;
    const auto* Glist=Cast<AGlistCharacter>(CharacterOwner);
    return bSprintRequested && !bBackward && (!Glist||Glist->CanSprint()) ? GetSprintSpeed() : GetWalkSpeed();
}
float UGlistMovementComponent::GetMaxAcceleration() const { return IsCrouching()?400.f:bSprintRequested ? SprintAcceleration : WalkAcceleration; }
void UGlistMovementComponent::SettleInitialFloor()
{
    if(!CharacterOwner||!CharacterOwner->HasAuthority()||!UpdatedComponent||Velocity.Z>1.f)return;
    FFindFloorResult Floor;
    ComputeFloorDist(UpdatedComponent->GetComponentLocation(),120.f,120.f,Floor,CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleRadius());
    if(!Floor.IsWalkableFloor()||Floor.HitResult.bStartPenetrating||Floor.FloorDist<0||Floor.FloorDist>120.f||Cast<ACharacter>(Floor.HitResult.GetActor()))return;
    FHitResult Hit;
    SafeMoveUpdatedComponent(FVector(0,0,-FMath::Max(0.f,Floor.FloorDist-2.15f)),UpdatedComponent->GetComponentQuat(),true,Hit);
    FindFloor(UpdatedComponent->GetComponentLocation(),CurrentFloor,false);
    if(CurrentFloor.IsWalkableFloor()){SetMovementMode(MOVE_Walking);SetBaseFromFloor(CurrentFloor);Velocity.Z=0.f;}
    bForceNextFloorCheck=true;
}
void UGlistMovementComponent::PhysicsRotation(float Dt)
{
    // Runs inside each predicted/server movement step, including correction replays.
    if (auto* G=Cast<AGlistCharacter>(CharacterOwner)) G->UpdateBodyFacing(Dt);
    else Super::PhysicsRotation(Dt);
}
void UGlistMovementComponent::UpdateFromCompressedFlags(uint8 Flags)
{
    Super::UpdateFromCompressedFlags(Flags);
    bSprintRequested = (Flags & FSavedMove_Character::FLAG_Custom_0) != 0;
    bThirdPersonFacing = (Flags & FSavedMove_Character::FLAG_Custom_1) != 0;
    if (auto* G=Cast<AGlistCharacter>(CharacterOwner); G && !G->IsLocallyControlled()) G->bFirstPerson = !bThirdPersonFacing;
}
FNetworkPredictionData_Client* UGlistMovementComponent::GetPredictionData_Client() const
{
    if (!ClientPredictionData) const_cast<UGlistMovementComponent*>(this)->ClientPredictionData = new FPrediction_Glist(*this);
    return ClientPredictionData;
}
