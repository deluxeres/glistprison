#include "GlistCharacter.h"

#include "Camera/CameraComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GlistPullUpBar.h"
#include "InputCoreTypes.h"

AGlistPullUpBar* AGlistCharacter::FindPullUpBar() const
{
    const FRotator View = Controller ? Controller->GetControlRotation() : GetActorRotation();
    AGlistPullUpBar* Best = nullptr;
    double Closest = TNumericLimits<double>::Max();
    for (TActorIterator<AGlistPullUpBar> It(GetWorld()); It; ++It)
    {
        const double Distance = FVector::DistSquared(It->GetUseLocation(), GetActorLocation());
        if (Distance < Closest && It->CanUse(*this, View))
        {
            Best = *It;
            Closest = Distance;
        }
    }
    return Best;
}

void AGlistCharacter::MountPullUpBar(AGlistPullUpBar& Bar, const FVector& Position, const FRotator& Facing)
{
    PullUpMountPosition = Position;
    PullUpBar = &Bar;
    StopJumping();
    RequestSprint(false);
    bBodyTurning = false;
    TurnDirection = 0.f;
    GetCharacterMovement()->StopMovementImmediately();
    GetCharacterMovement()->DisableMovement();
    SetActorLocationAndRotation(Position, Facing, false, nullptr, ETeleportType::TeleportPhysics);
    OnRep_PullUpBar();
    ForceNetUpdate();
}

void AGlistCharacter::ReleasePullUpBar()
{
    PullUpBar = nullptr;
    GetCharacterMovement()->SetMovementMode(MOVE_Falling);
    OnRep_PullUpBar();
    ForceNetUpdate();
}

void AGlistCharacter::OnRep_PullUpBar()
{
    if (!IsLocallyControlled())
        return;

    bPullUpGripSent = false;
    PullUpKeyPulse = 0.f;
    if (PullUpBar && !bPullUpCameraActive)
    {
        const FVector Normal = PullUpBar->GetActorForwardVector();
        const bool bFront = FVector::DotProduct(PullUpMountPosition - PullUpBar->GetActorLocation(), Normal) >= 0.f;
        const FRotator Facing = (bFront ? -Normal : Normal).Rotation();
        if (!HasAuthority())
        {
            StopJumping();
            RequestSprint(false);
            GetCharacterMovement()->StopMovementImmediately();
            GetCharacterMovement()->DisableMovement();
            SetActorLocationAndRotation(PullUpMountPosition, Facing, false, nullptr, ETeleportType::TeleportPhysics);
        }
        bRestoreFirstPersonAfterPullUp = bFirstPerson;
        bFirstPerson = false;
        bPullUpCameraActive = true;
        if (Controller)
            Controller->SetControlRotation(FRotator(-9.f, Facing.Yaw + 32.f, 0.f));
    }
    else if (!PullUpBar && bPullUpCameraActive)
    {
        bFirstPerson = bRestoreFirstPersonAfterPullUp;
        bPullUpCameraActive = false;
        if (!HasAuthority() && GetCharacterMovement()->MovementMode == MOVE_None)
            GetCharacterMovement()->SetMovementMode(MOVE_Falling);
    }
    FirstPersonCamera->SetActive(bFirstPerson);
    ThirdPersonCamera->SetActive(!bFirstPerson);
    GetMesh()->SetOwnerNoSee(bFirstPerson);
}

void AGlistCharacter::JumpOrPullUp()
{
    if (!PullUpBar)
    {
        Jump();
        return;
    }
    if (IsPauseMenuOpen())
        return;

    PullUpKeyPulse = 1.f;
    UpdatePullUpInput(0.f);
    if (bPullUpGripSent)
        ServerTapPullUp();
}

void AGlistCharacter::UpdatePullUpInput(float DeltaSeconds)
{
    if (!PullUpBar || !IsLocallyControlled())
        return;

    PullUpKeyPulse = FMath::Max(0.f, PullUpKeyPulse - DeltaSeconds * 6.f);
    const auto* PC = Cast<APlayerController>(Controller);
    const bool bHeld = PC && !IsPauseMenuOpen()
        && PC->IsInputKeyDown(EKeys::LeftMouseButton) && PC->IsInputKeyDown(EKeys::RightMouseButton);
    if (bHeld != bPullUpGripSent)
    {
        bPullUpGripSent = bHeld;
        ServerSetPullUpGrip(bHeld);
    }
}

void AGlistCharacter::ServerSetPullUpGrip_Implementation(bool bHeld)
{
    if (PullUpBar)
        PullUpBar->SetGrip(*this, bHeld);
}

void AGlistCharacter::ServerTapPullUp_Implementation()
{
    if (PullUpBar)
        PullUpBar->Press(*this);
}
