#include "GlistBenchPress.h"

#include "Components/StaticMeshComponent.h"
#include "GlistCharacter.h"

namespace
{
constexpr float RackClearance = 13.f;
constexpr float PressForwardOffset = 25.f;
constexpr float PressLowerOffset = 5.f;
}

AGlistBenchPress::AGlistBenchPress()
{
    UseRadius = 200.f;
    GripHalfSpan = 29.f;
}

void AGlistBenchPress::BeginPlay()
{
    Super::BeginPlay();
    if (const AActor* Equipment = GetAttachParentActor())
    {
        TInlineComponentArray<USceneComponent*> Parts(Equipment);
        for (USceneComponent* Part : Parts)
        {
            const FName Name = Part->GetFName();
            if (Name == TEXT("BarbellMesh")) Barbell = Cast<UStaticMeshComponent>(Part);
            else if (Name == TEXT("BarbellRest")) Rest = Part;
            else if (Name == TEXT("BarbellTop")) Top = Part;
            else if (Name == TEXT("BarbellBottom")) Bottom = Part;
            else if (Name == TEXT("PlayerPosition")) Pad = Part;
        }
    }
    if (Barbell && Rest && Top && Bottom && Pad)
    {
        Barbell->SetMobility(EComponentMobility::Movable);
        // The large inner plates must sit outside the rack. Extend only the axis of the shaft.
        FVector Scale = Barbell->GetRelativeScale3D();
        Scale.X *= 1.18;
        Barbell->SetRelativeScale3D(Scale);
    }
    OnOccupantChanged();
}

void AGlistBenchPress::OnOccupantChanged()
{
    SetActorTickEnabled(Barbell && (IsOccupied() || Unrack > 0.f));
}

bool AGlistBenchPress::IsReadyToLift() const
{
    return Unrack >= 1.f;
}

bool AGlistBenchPress::FindMountPosition(const AGlistCharacter& Player, FVector& Mount) const
{
    if (!Barbell || !Rest || !Top || !Bottom || !Pad)
        return false;
    // The capsule stays at the clear approach point. Only the exercise pose moves onto the seat.
    Mount = Player.GetActorLocation();
    return true;
}

FRotator AGlistBenchPress::GetMountFacing(const FVector&) const
{
    return GetActorRotation();
}

FVector AGlistBenchPress::GetUseLocation() const
{
    return GetActorLocation();
}

FVector AGlistBenchPress::GetPadLocation() const
{
    return Pad ? Pad->GetComponentLocation() : GetActorLocation();
}

FVector AGlistBenchPress::GetBarCenter() const
{
    return Barbell ? Barbell->GetComponentLocation() : GetActorLocation();
}

FVector AGlistBenchPress::GetPressBottom() const
{
    const FVector Origin = Bottom ? Bottom->GetComponentLocation() : GetActorLocation();
    return Origin + GetActorForwardVector() * PressForwardOffset - FVector(0, 0, PressLowerOffset);
}

FVector AGlistBenchPress::GetGripPoint(const AGlistCharacter&, bool bRight) const
{
    return GetBarCenter() + GetActorRightVector() * (bRight ? GripHalfSpan : -GripHalfSpan)
        - GetActorForwardVector() * 5.f - FVector(0, 0, 4.5);
}

void AGlistBenchPress::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (!Barbell || !Rest || !Top || !Bottom)
        return;

    Unrack = FMath::FInterpConstantTo(Unrack, IsOccupied() ? 1.f : 0.f, DeltaSeconds, 1.4f);
    VisibleProgress = FMath::FInterpConstantTo(VisibleProgress, GetProgress(), DeltaSeconds, 2.8f);
    const FVector BottomLocation = GetPressBottom();
    const FVector TopLocation = BottomLocation + (Top->GetComponentLocation() - Bottom->GetComponentLocation()).GetClampedToMaxSize(MaxPressTravel);
    const FVector Press = FMath::Lerp(BottomLocation, TopLocation,
        FMath::SmoothStep(0.f, 1.f, VisibleProgress));
    const FVector RestLocation = Rest->GetComponentLocation();
    const float Lift = FMath::SmoothStep(0.f, .22f, Unrack);
    const float Advance = FMath::SmoothStep(.22f, .52f, Unrack);
    const float Lower = FMath::SmoothStep(.52f, 1.f, Unrack);
    // Lift out of the hooks first, then move toward the chest before lowering.
    const FVector AboveHooks = RestLocation + FVector(0, 0, RackClearance) * Lift;
    const FVector ClearOfRack = FMath::Lerp(AboveHooks, FVector(Press.X, Press.Y, AboveHooks.Z), Advance);
    const FVector Position = FMath::Lerp(ClearOfRack, Press, Lower);
    Barbell->SetWorldLocation(Position, false, nullptr, ETeleportType::TeleportPhysics);
    if (!IsOccupied())
        SetActorTickEnabled(Unrack > 0.f);
}
