#include "GlistAnimInstance.h"
#include "GlistCharacter.h"
#include "GlistMovementComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"

void UGlistAnimInstance::NativeInitializeAnimation()
{
    Super::NativeInitializeAnimation();
    bInitialized = false;
    bHadAir = false;
    LandingTime = 0.f;
    for (FFootState& Foot : Feet) Foot = FFootState();
}
void UGlistAnimInstance::NativeUpdateAnimation(float Dt)
{
    Super::NativeUpdateAnimation(Dt);
    const AGlistCharacter* Character = Cast<AGlistCharacter>(TryGetPawnOwner());
    if (!Character || Dt <= UE_SMALL_NUMBER || !GetSkelMeshComponent()) return;
    Dt = FMath::Min(Dt,.1f);
    const FVector Velocity = Character->GetVelocity();
    const FVector LocalVelocity = Character->GetActorQuat().UnrotateVector(Velocity);
    const FVector Location = Character->GetActorLocation();
    const bool bTeleported = bInitialized && FVector::DistSquared(Location,PreviousLocation) > FMath::Square(150.f);
    const FVector Acceleration = bInitialized && !bTeleported ? (Velocity-PreviousVelocity)/Dt : FVector::ZeroVector;
    const FVector LocalAcceleration = Character->GetActorQuat().UnrotateVector(Acceleration);
    Speed = Velocity.Size2D();
    ForwardSpeed = FMath::FInterpTo(ForwardSpeed,LocalVelocity.X,Dt,12.f);
    RightSpeed = FMath::FInterpTo(RightSpeed,LocalVelocity.Y,Dt,12.f);
    const UCharacterMovementComponent* Move = Character->GetCharacterMovement();
    const bool bInAir = Move->IsFalling();
    if (bInAir && !bHadAir) bBackJump = LocalVelocity.X < -40.f;
    if (!bInAir && bHadAir) LandingTime = .22f;
    LandingTime = FMath::Max(0.f,LandingTime-Dt);
    bRising = bInAir && Velocity.Z > 15.f;
    bJumpForward = bRising && !bBackJump;
    bJumpBackward = bRising && bBackJump;
    bFalling = bInAir && !bRising;
    bLanding = !bInAir && LandingTime > 0.f;
    bTurnLeft = !bInAir && !bLanding && Speed < 8.f && Character->bBodyTurning && Character->TurnDirection < 0.f;
    bTurnRight = !bInAir && !bLanding && Speed < 8.f && Character->bBodyTurning && Character->TurnDirection > 0.f;
    bGround = !bInAir && !bLanding && !bTurnLeft && !bTurnRight;
    bHadAir = bInAir;
    float Direction = FMath::RadiansToDegrees(FMath::Atan2(LocalVelocity.Y,LocalVelocity.X));
    if (FMath::Abs(Direction) > 135.f) Direction = FMath::UnwindDegrees(Direction+180.f);
    if (Speed < 8.f) Direction = 0.f;
    // Available clips cover forward/backward. Procedural lower-body warping supplies strafing.
    OrientationYaw = FMath::UnwindDegrees(FMath::FixedTurn(OrientationYaw,FMath::Clamp(Direction,-90.f,90.f),Dt*420.f));
    const FRotator LookDelta = (Character->GetLookRotation()-Character->GetActorRotation()).GetNormalized();
    AimYaw = FMath::FInterpTo(AimYaw,FMath::Clamp(LookDelta.Yaw,-MaxAimYaw,MaxAimYaw),Dt,10.f);
    AimPitch = FMath::FInterpTo(AimPitch,FMath::Clamp(LookDelta.Pitch,-60.f,65.f),Dt,10.f);
    const float GroundAlpha = bInAir ? .2f : 1.f;
    const float RunBias = FMath::GetMappedRangeValueClamped(FVector2D(220,450),FVector2D(0,2.2f),Speed);
    LeanForward = FMath::FInterpTo(LeanForward,GroundAlpha*FMath::Clamp(LocalAcceleration.X/140.f+RunBias,-MaxLeanDegrees,MaxLeanDegrees),Dt,7.f);
    LeanRight = FMath::FInterpTo(LeanRight,GroundAlpha*FMath::Clamp(LocalAcceleration.Y/160.f,-MaxLeanDegrees,MaxLeanDegrees),Dt,7.f);
    PelvisRotation = FRotator(-LeanRight,OrientationYaw,-LeanForward);
    SpineRotation = FRotator(0,-OrientationYaw*.35f+AimYaw*.18f,AimPitch*.08f);
    Spine1Rotation = FRotator(0,-OrientationYaw*.35f+AimYaw*.18f,AimPitch*.12f);
    Spine2Rotation = FRotator(0,-OrientationYaw*.30f+AimYaw*.19f,AimPitch*.15f);
    NeckRotation = FRotator(0,AimYaw*.15f,AimPitch*.20f);
    HeadRotation = FRotator(0,AimYaw*.30f,AimPitch*.45f);
    const float Nominal = FMath::Lerp(220.f,450.f,FMath::Clamp((Speed-220.f)/230.f,0.f,1.f));
    PlaybackRate = Speed < 8.f ? 1.f : FMath::Clamp(Speed/Nominal,.4f,1.25f);
    if (bTeleported) { for (FFootState& Foot : Feet) Foot = FFootState(); PelvisOffset = 0.f; }

    PreviousVelocity = Velocity;
    PreviousLocation = Location;
    bInitialized = true;
}
FString UGlistAnimInstance::LocomotionSummary() const
{
    return FString::Printf(TEXT("speed=%.1f forward=%.1f right=%.1f ground=%d rise=%d fall=%d land=%d turnL=%d turnR=%d IK=%.2f/%.2f"),Speed,ForwardSpeed,RightSpeed,bGround,bRising,bFalling,bLanding,bTurnLeft,bTurnRight,LeftIKAlpha,RightIKAlpha);
}
