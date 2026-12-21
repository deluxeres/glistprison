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
    LandingElapsed = 1.f;
    GroundContactWeight = 1.f;
    JumpLandTime = 0.f;
    AirTime=0.f;
    bHasGrounded=false;bFromJump=false;
    for (FFootState& Foot : Feet) Foot = FFootState();
}
void UGlistAnimInstance::NativeUpdateAnimation(float Dt)
{
    Super::NativeUpdateAnimation(Dt);
    const AGlistCharacter* Character = Cast<AGlistCharacter>(TryGetPawnOwner());
    if (!Character || Dt <= UE_SMALL_NUMBER || !GetSkelMeshComponent()) return;
    bOnPullUpBar = Character->GetPullUpBar() != nullptr;
    Dt = FMath::Min(Dt,.1f);
    const FVector Velocity = Character->GetVelocity();
    const FVector LocalVelocity = Character->GetActorQuat().UnrotateVector(Velocity);
    const FVector Location = Character->GetActorLocation();
    const bool bTeleported = bInitialized && FVector::DistSquared(Location,PreviousLocation) > FMath::Square(150.f);
    const FVector Acceleration = bInitialized && !bTeleported ? (Velocity-PreviousVelocity)/Dt : FVector::ZeroVector;
    const FVector LocalAcceleration = Character->GetActorQuat().UnrotateVector(Acceleration);
    Speed = Velocity.Size2D();
    // Physics already smooths acceleration/braking; a second long filter makes feet trail the capsule.
    ForwardSpeed = LocalVelocity.X;
    RightSpeed = LocalVelocity.Y;
    const UCharacterMovementComponent* Move = Character->GetCharacterMovement();
    bHasGrounded|=Move->IsMovingOnGround();
    // A small spawn floor gap must not show the curled jump apex before the first floor update.
    const bool bInAir = Move->IsFalling()&&(bHasGrounded||Velocity.Z>60.f||Velocity.Z<-150.f);
    bCrouched=Character->bIsCrouched&&!bInAir;
    if (bInAir && !bHadAir)
    {
        bBackJump = LocalVelocity.X < -40.f;
        AirTime = 0.f;
        bFromJump = Velocity.Z > 60.f;
    }
    if (bInAir)AirTime+=Dt;
    const float RecoveryDuration = FMath::Clamp(LandingDuration, .28f, .65f);
    const bool bJustLanded = !bInAir && bHadAir && AirTime > .08f && !bTeleported;
    if (bJustLanded)
    {
        // Start on the contact key. A repeat jump must not change the direction of the outgoing pose.
        LandingElapsed = 0.f;
        bLandedBackward = bBackJump;
    }
    else if (!bInAir)
    {
        LandingElapsed = bTeleported ? RecoveryDuration : FMath::Min(LandingElapsed + Dt, RecoveryDuration);
    }
    const float Recovery = FMath::Clamp(LandingElapsed / RecoveryDuration, 0.f, 1.f);
    GroundContactWeight = bInAir ? 0.f : FMath::SmoothStep(0.f, .65f, Recovery);
    bRising = bInAir && Velocity.Z > 15.f;
    bJumpForward = bRising && !bBackJump;
    bJumpBackward = bRising && bBackJump;
    bFalling = bInAir && !bRising;
    // Let locomotion start blending while the landing clip still has recovery frames to play.
    bLanding = !bInAir && Recovery < .42f;
    bFallingForward=bFalling&&!bBackJump;bFallingBackward=bFalling&&bBackJump;
    bLandingForward = bLanding && !bLandedBackward;
    bLandingBackward = bLanding && bLandedBackward;
    // Sample complete flight poses from actual vertical velocity: never freeze at the apex or restart a loop.
    const float LaunchSpeed=FMath::Max(100.f,Move->JumpZVelocity);
    JumpRiseTime=(bBackJump?BackRiseClipLength:RiseClipLength)*FMath::Clamp(1.f-float(Velocity.Z)/LaunchSpeed,0.f,1.f);
    JumpFallTime=(bBackJump?BackFallClipLength:FallClipLength)*(bFromJump?FMath::Clamp(-float(Velocity.Z)/LaunchSpeed,0.f,1.f):1.f);
    if (!bInAir) JumpLandTime = (bLandedBackward ? BackLandClipLength : LandClipLength) * Recovery;
    const bool bCanTurn = !bCrouched && !bInAir && Recovery >= 1.f && Speed < 8.f && Character->bBodyTurning;
    bTurnLeft = bCanTurn && Character->TurnDirection < 0.f;
    bTurnRight = bCanTurn && Character->TurnDirection > 0.f;
    bGround = !bCrouched && !bInAir && !bLanding && !bTurnLeft && !bTurnRight;
    bHadAir = bInAir;
    const float Direction = FMath::RadiansToDegrees(FMath::Atan2(LocalVelocity.Y,LocalVelocity.X));
    const float Angle = FMath::Abs(Direction);
    // Both clips contribute around the side/back diagonal. Turn the hips through the same range
    // instead of flipping from forward stride orientation to backward stride at a single angle.
    const float ForwardYaw = FMath::Min(Angle, 65.f);
    const float BackwardYaw = FMath::Max(Angle - 180.f, -65.f);
    const float DirectionalYaw = FMath::Lerp(ForwardYaw, BackwardYaw, FMath::SmoothStep(92.f, 138.f, Angle));
    const float TurnWeight = bCrouched ? 0.f : FMath::SmoothStep(6.f, 42.f, Speed);
    OrientationYaw = FMath::FInterpTo(OrientationYaw, DirectionalYaw * FMath::Sign(Direction) * TurnWeight, Dt, 12.f);
    const FRotator LookDelta = (Character->GetLookRotation()-Character->GetActorRotation()).GetNormalized();
    AimYaw = FMath::FInterpTo(AimYaw,FMath::Clamp(LookDelta.Yaw,-MaxAimYaw,MaxAimYaw),Dt,10.f);
    AimPitch = FMath::FInterpTo(AimPitch,FMath::Clamp(LookDelta.Pitch,-60.f,65.f),Dt,10.f);
    const float GroundAlpha = bInAir ? .2f : bCrouched?.4f:1.f;
    const auto* GlistMove=CastChecked<UGlistMovementComponent>(Move);
    const float RunBias = FMath::GetMappedRangeValueClamped(FVector2D(GlistMove->GetWalkSpeed(),GlistMove->GetSprintSpeed()),FVector2D(0,2.2f),Speed);
    LeanForward = FMath::FInterpTo(LeanForward,GroundAlpha*FMath::Clamp(LocalAcceleration.X/140.f+RunBias,-MaxLeanDegrees,MaxLeanDegrees),Dt,7.f);
    LeanRight = FMath::FInterpTo(LeanRight,GroundAlpha*FMath::Clamp(LocalAcceleration.Y/160.f,-MaxLeanDegrees,MaxLeanDegrees),Dt,7.f);
    PelvisRotation = FRotator(-LeanRight,OrientationYaw,-LeanForward);
    SpineRotation = FRotator(0,-OrientationYaw*.35f+AimYaw*.18f,AimPitch*.08f);
    Spine1Rotation = FRotator(0,-OrientationYaw*.35f+AimYaw*.18f,AimPitch*.12f);
    Spine2Rotation = FRotator(0,-OrientationYaw*.30f+AimYaw*.19f,AimPitch*.15f);
    NeckRotation = FRotator(0,AimYaw*.15f,AimPitch*.20f);
    HeadRotation = FRotator(0,AimYaw*.30f,AimPitch*.45f);
    // Gait samples are calibrated to cm/s by the authoring builder. Idle blending already shortens the stride.
    PlaybackRate=1.f;
    if (bTeleported) { for (FFootState& Foot : Feet) Foot = FFootState(); PelvisOffset = 0.f; }

    PreviousVelocity = Velocity;
    PreviousLocation = Location;
    bInitialized = true;
}
FString UGlistAnimInstance::LocomotionSummary() const
{
    return FString::Printf(TEXT("speed=%.1f forward=%.1f right=%.1f ground=%d rise=%d fall=%d land=%d turnL=%d turnR=%d IK=%.2f/%.2f"),Speed,ForwardSpeed,RightSpeed,bGround,bRising,bFalling,bLanding,bTurnLeft,bTurnRight,LeftIKAlpha,RightIKAlpha);
}
