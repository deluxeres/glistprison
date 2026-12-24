#include "GlistPullUpBar.h"

#include "Components/CapsuleComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GlistCharacter.h"
#include "Net/UnrealNetwork.h"

namespace
{
constexpr float MountHeight = 99.f;
constexpr float TapWindow = .38f;
constexpr float DescentSeconds = .9f;
}

AGlistPullUpBar::AGlistPullUpBar()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("GripCenter")));
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.bStartWithTickEnabled = false;
    bReplicates = true;
    SetNetUpdateFrequency(24.f);
}

bool AGlistPullUpBar::IsOccupied() const
{
    return IsValid(Occupant);
}

bool AGlistPullUpBar::CanUse(const AGlistCharacter& Player, const FRotator& View) const
{
    if (IsValid(Occupant) || Player.GetPullUpBar() || !Player.GetCharacterMovement()->IsMovingOnGround() || Player.bIsCrouched)
        return false;

    const FVector Offset = GetUseLocation() - Player.GetActorLocation();
    if (FMath::Abs(Offset.Z) > 85.f || Offset.SizeSquared2D() > FMath::Square(UseRadius))
        return false;

    const FVector Facing = FRotator(0, View.Yaw, 0).Vector();
    if (Offset.SizeSquared2D() >= FMath::Square(45.f) && FVector::DotProduct(Facing, Offset.GetSafeNormal2D()) <= .28f)
        return false;

    FCollisionQueryParams Query(SCENE_QUERY_STAT(PullUpReach), false, &Player);
    Query.AddIgnoredActor(GetAttachParentActor());
    return !GetWorld()->LineTraceTestByChannel(Player.GetActorLocation(), GetUseLocation(), ECC_Visibility, Query);
}

bool AGlistPullUpBar::TryMount(AGlistCharacter& Player, const FRotator& View)
{
    if (!HasAuthority() || !CanUse(Player, View))
        return false;
    FVector Mount;
    if (!FindMountPosition(Player, Mount))
        return false;

    Occupant = &Player;
    Progress = 0.f;
    Repetitions = 0;
    bGripHeld = false;
    bLowering = false;
    LastPressTime = -100.f;
    Player.MountPullUpBar(*this, Mount, GetMountFacing(Mount));
    SetActorTickEnabled(true);
    OnOccupantChanged();
    ForceNetUpdate();
    return true;
}

FRotator AGlistPullUpBar::GetMountFacing(const FVector& MountPosition) const
{
    const FVector Normal = GetActorForwardVector();
    return (FVector::DotProduct(MountPosition - GetActorLocation(), Normal) >= 0.f ? -Normal : Normal).Rotation();
}

bool AGlistPullUpBar::FindMountPosition(const AGlistCharacter& Player, FVector& Mount) const
{
    const FVector Normal = GetActorForwardVector().GetSafeNormal2D();
    const float Side = FVector::DotProduct(Player.GetActorLocation() - GetActorLocation(), Normal) >= 0.f ? 1.f : -1.f;
    const FVector Away = Normal * Side;
    const FRotator Facing = (-Away).Rotation();
    const UCapsuleComponent* Capsule = Player.GetCapsuleComponent();
    FCollisionQueryParams Query(SCENE_QUERY_STAT(PullUpMount), false, &Player);
    for (const float Depth : {41.f, 55.f, 69.f})
    {
        Mount = GetActorLocation() + Away * Depth - FVector(0, 0, MountHeight);
        if (!GetWorld()->OverlapBlockingTestByProfile(Mount, Facing.Quaternion(), Capsule->GetCollisionProfileName(),
            Capsule->GetCollisionShape(), Query))
            return true;
    }
    return false;
}

void AGlistPullUpBar::Release(AGlistCharacter& Player)
{
    if (!HasAuthority() || Occupant != &Player)
        return;

    Occupant = nullptr;
    bGripHeld = false;
    Player.ReleasePullUpBar();
    SetActorTickEnabled(false);
    OnOccupantChanged();
    ForceNetUpdate();
}

void AGlistPullUpBar::SetGrip(const AGlistCharacter& Player, bool bHeld)
{
    if (!HasAuthority() || Occupant != &Player || bHeld == bGripHeld)
        return;

    bGripHeld = bHeld;
    LastPressTime = -100.f;
}

void AGlistPullUpBar::Press(const AGlistCharacter& Player)
{
    if (HasAuthority() && Occupant == &Player && bGripHeld && !bLowering && IsReadyToLift())
    {
        const float Now = GetWorld()->GetTimeSeconds();
        if (Now - LastPressTime >= .06f)
            LastPressTime = Now;
    }
}

void AGlistPullUpBar::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (!HasAuthority())
        return;
    if (!IsValid(Occupant))
    {
        SetActorTickEnabled(false);
        return;
    }
    if (!Occupant->GetController())
    {
        Release(*Occupant);
        return;
    }

    if (bLowering)
    {
        Progress = FMath::Max(0.f, Progress - DeltaSeconds / DescentSeconds);
        bLowering = Progress > 0.f;
        return;
    }

    const bool bPulling = bGripHeld && GetWorld()->GetTimeSeconds() - LastPressTime <= TapWindow;
    Progress = FMath::Clamp(Progress + DeltaSeconds * (bPulling ? 1.f / FMath::Max(1.f, RepetitionSeconds) : -.7f), 0.f, 1.f);
    if (Progress >= 1.f)
    {
        ++Repetitions;
        bLowering = true;
        LastPressTime = -100.f;
        ForceNetUpdate();
    }
}

FVector AGlistPullUpBar::GetGripPoint(const AGlistCharacter& Player, bool bRight) const
{
    return GetActorLocation() + Player.GetActorRightVector() * (bRight ? GripHalfSpan : -GripHalfSpan)
        - Player.GetActorForwardVector() * 3.f + FVector(0, 0, 4.5);
}

void AGlistPullUpBar::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Reason == EEndPlayReason::Destroyed && IsValid(Occupant))
        Release(*Occupant);
    Super::EndPlay(Reason);
}

void AGlistPullUpBar::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AGlistPullUpBar, Occupant);
    DOREPLIFETIME(AGlistPullUpBar, Progress);
    DOREPLIFETIME(AGlistPullUpBar, Repetitions);
}
