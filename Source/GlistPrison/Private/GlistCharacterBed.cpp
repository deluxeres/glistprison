#include "GlistCharacter.h"

#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"

namespace
{
constexpr double BedUseRange = 90.0;
constexpr double SleepCapsuleHeight = 60.0;

bool GetBedSurface(const AStaticMeshActor& Bed, FVector& Center, FVector& HeadDirection)
{
    const auto* Component = Bed.GetStaticMeshComponent();
    const UStaticMesh* Mesh = Component->GetStaticMesh();
    if (!Mesh) return false;

    const FName Name = Mesh->GetFName();
    static const FName CotName(TEXT("Meshy_AI_old_rusty_cot_20260415_texture"));
    static const FName IronBedName(TEXT("Meshy_AI_Rusty_Iron_Bed_20260414_texture"));
    if (Name != CotName && Name != IronBedName) return false;

    // The local bounds include the headboard. The mattress tops are near local Z=3.
    const FTransform& Transform = Component->GetComponentTransform();
    Center = Transform.TransformPosition(FVector(0, 0, Name == CotName ? 3.2 : 2.9));
    HeadDirection = Transform.TransformVector(FVector(0, 1, 0)).GetSafeNormal2D();
    return !HeadDirection.IsNearlyZero();
}
}

void AGlistCharacter::LoadSleepAnimations()
{
    for (const auto& Asset : SleepAnimationAssets)
        SleepAnimations.Add(Asset.LoadSynchronous());
}

bool AGlistCharacter::CanUseBed(const AStaticMeshActor& Bed, double& DistanceSquared) const
{
    if (PullUpBar || IsSleeping() || bIsCrouched || !GetCharacterMovement()->IsMovingOnGround()
        || !SleepAnimations.IsValidIndex(CharacterVariant) || !SleepAnimations[CharacterVariant])
        return false;

    FVector Center, HeadDirection;
    if (!GetBedSurface(Bed, Center, HeadDirection)) return false;
    const auto* Component = Bed.GetStaticMeshComponent();
    const FTransform& Transform = Component->GetComponentTransform();
    const FVector Local = Transform.InverseTransformPosition(GetActorLocation());
    const FVector Extent = Component->GetStaticMesh()->GetBounds().BoxExtent;
    const FVector Nearby = Transform.TransformPosition(FVector(
        FMath::Clamp(Local.X, -Extent.X, Extent.X), FMath::Clamp(Local.Y, -Extent.Y, Extent.Y), 3));
    DistanceSquared = FVector::DistSquared2D(Nearby, GetActorLocation());
    if (DistanceSquared > FMath::Square(BedUseRange) || FMath::Abs(GetActorLocation().Z - Center.Z) > 85)
        return false;

    const FCollisionQueryParams Query(SCENE_QUERY_STAT(GlistBed), false, this);
    FHitResult Hit;
    if (GetWorld()->LineTraceSingleByChannel(Hit, GetPawnViewLocation(), Center + FVector(0, 0, 12), ECC_Visibility, Query)
        && Hit.GetActor() != &Bed)
        return false;

    for (TActorIterator<AGlistCharacter> It(GetWorld()); It; ++It)
        if (It->SleepingBed == &Bed) return false;
    return true;
}

AStaticMeshActor* AGlistCharacter::FindSleepingBed(double* OutDistanceSquared) const
{
    if (PullUpBar || IsSleeping() || bIsCrouched || !GetCharacterMovement()->IsMovingOnGround()) return nullptr;
    AStaticMeshActor* Nearest = nullptr;
    double NearestDistance = TNumericLimits<double>::Max();
    for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
    {
        if (FVector::DistSquared2D(It->GetActorLocation(), GetActorLocation()) > FMath::Square(350.0)) continue;
        double Distance = 0;
        if (CanUseBed(**It, Distance) && Distance < NearestDistance)
        {
            Nearest = *It;
            NearestDistance = Distance;
        }
    }
    if (Nearest && OutDistanceSquared) *OutDistanceSquared = NearestDistance;
    return Nearest;
}

void AGlistCharacter::LieOnBed(AStaticMeshActor& Bed)
{
    double Distance;
    FVector Center, HeadDirection;
    if (!CanUseBed(Bed, Distance) || !GetBedSurface(Bed, Center, HeadDirection)) return;

    WakePosition = GetActorLocation();
    WakeFacing = GetActorRotation();
    SleepingBed = &Bed;
    OnRep_SleepingBed();
    // In the supplied animation the head points opposite the character's forward axis.
    SetActorLocationAndRotation(Center + FVector(0, 0, SleepCapsuleHeight),
        (-HeadDirection).Rotation(), false, nullptr, ETeleportType::TeleportPhysics);
    ForceNetUpdate();
}

void AGlistCharacter::LeaveBed()
{
    const auto* Capsule = GetCapsuleComponent();
    const FCollisionShape Shape = FCollisionShape::MakeCapsule(
        Capsule->GetScaledCapsuleRadius(), Capsule->GetScaledCapsuleHalfHeight());
    FCollisionQueryParams Query(SCENE_QUERY_STAT(GlistBedExit), false, this);
    FVector Exit = WakePosition;
    // The original approach can have been occupied by another pawn while the bed was in use.
    if (GetWorld()->OverlapBlockingTestByProfile(Exit, FQuat::Identity, Capsule->GetCollisionProfileName(), Shape, Query))
    {
        FVector Center, HeadDirection;
        if (!SleepingBed || !GetBedSurface(*SleepingBed, Center, HeadDirection)) return;
        Query.AddIgnoredActor(SleepingBed.Get());
        const FVector Side = FVector::CrossProduct(FVector::UpVector, HeadDirection);
        const FVector Candidates[] = {Side * 140, -Side * 140, -HeadDirection * 200, HeadDirection * 200};
        bool bFound = false;
        for (const FVector& Offset : Candidates)
        {
            const FVector Candidate(Center.X + Offset.X, Center.Y + Offset.Y, WakePosition.Z);
            FHitResult Floor;
            if (GetWorld()->LineTraceSingleByChannel(Floor, Candidate, Candidate - FVector(0, 0, 160), ECC_Visibility, Query)
                && Floor.Normal.Z >= GetCharacterMovement()->GetWalkableFloorZ())
            {
                const FVector StandingPoint = Floor.ImpactPoint + FVector(0, 0, Capsule->GetScaledCapsuleHalfHeight() + 2.5);
                if (!GetWorld()->OverlapBlockingTestByProfile(StandingPoint, FQuat::Identity, Capsule->GetCollisionProfileName(), Shape, Query)
                    && !GetWorld()->LineTraceTestByChannel(Center + FVector(0, 0, 50), StandingPoint, ECC_Visibility, Query))
                {
                    Exit = StandingPoint;
                    bFound = true;
                    break;
                }
            }
        }
        if (!bFound) return;
    }
    SetActorLocationAndRotation(Exit, WakeFacing, false, nullptr, ETeleportType::TeleportPhysics);
    SleepingBed = nullptr;
    OnRep_SleepingBed();
    ForceNetUpdate();
}

void AGlistCharacter::OnRep_SleepingBed()
{
    const bool bShouldSleep = IsSleeping();
    if (bShouldSleep == bSleepPoseActive) return;
    bSleepPoseActive = bShouldSleep;

    auto* Body = GetMesh();
    auto* Move = GetCharacterMovement();
    auto* Capsule = GetCapsuleComponent();
    if (bShouldSleep)
    {
        StopJumping();
        RequestSprint(false);
        RestoreBodyTurn(false, GetActorRotation().Yaw, 0);
        Move->StopMovementImmediately();
        Move->DisableMovement();
        WakeCollision = Capsule->GetCollisionEnabled();
        Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        WakeMeshTransform = Body->GetRelativeTransform();
        WakeAnimClass = Body->GetAnimClass();
        const double Scale = GetActorScale3D().Z;
        const double PoseLift = CharacterVariant == 1 ? 12.0 : 3.0;
        Body->SetRelativeLocation(FVector(0, 0, (-SleepCapsuleHeight + PoseLift) / Scale));
        if (SleepAnimations.IsValidIndex(CharacterVariant) && SleepAnimations[CharacterVariant])
            Body->PlayAnimation(SleepAnimations[CharacterVariant], true);
    }
    else
    {
        Body->SetRelativeTransform(WakeMeshTransform);
        Body->SetAnimationMode(EAnimationMode::AnimationBlueprint);
        Body->SetAnimInstanceClass(WakeAnimClass);
        Capsule->SetCollisionEnabled(WakeCollision);
        if (Move->MovementMode == MOVE_None)
            Move->SetMovementMode(MOVE_Falling);
    }

    if (!IsLocallyControlled()) return;
    if (bShouldSleep)
    {
        bWakeFirstPerson = bFirstPerson;
        bFirstPerson = false;
        WakeCameraDistance = ThirdPersonBoom->TargetArmLength;
        bWakeCameraCollision = ThirdPersonBoom->bDoCollisionTest;
        // A short overhead view stays in the bed footprint. Some beds have a
        // collision box that includes the space above the mattress.
        ThirdPersonBoom->TargetArmLength = 150.f;
        ThirdPersonBoom->bDoCollisionTest = false;
        ThirdPersonBoom->SetRelativeLocation(FVector(0, 0, -18));
        if (Controller)
        {
            WakeView = Controller->GetControlRotation();
            FVector Center, HeadDirection;
            if (GetBedSurface(*SleepingBed, Center, HeadDirection))
            {
                const FVector Side = FVector::CrossProduct(FVector::UpVector, HeadDirection);
                const FVector Approach = (Center - GetActorLocation()).GetSafeNormal2D();
                const FVector TowardBed = Approach.IsNearlyZero() ? WakeView.Vector() : Approach;
                const FVector Direction = Side * FMath::Sign(FVector::DotProduct(TowardBed, Side)) + HeadDirection * .25;
                Controller->SetControlRotation(FRotator(-64, Direction.Rotation().Yaw, 0));
            }
        }
    }
    else
    {
        bFirstPerson = bWakeFirstPerson;
        if (Controller) Controller->SetControlRotation(WakeView);
        ThirdPersonBoom->TargetArmLength = WakeCameraDistance;
        ThirdPersonBoom->bDoCollisionTest = bWakeCameraCollision;
        ThirdPersonBoom->SetRelativeLocation(FVector(0, 0, StandingBoomZ));
    }
    FirstPersonCamera->SetActive(bFirstPerson);
    ThirdPersonCamera->SetActive(!bFirstPerson);
    Body->SetOwnerNoSee(bFirstPerson);
}
