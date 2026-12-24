#include "GlistCharacter.h"

#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
constexpr float GestureDuration = .44f;
}

void AGlistCharacter::CreateFirstPersonInteractionHand()
{
    FirstPersonCamera->SetEnableFirstPersonScale(true);
    FirstPersonCamera->SetFirstPersonScale(.65f);

    FirstPersonInteractionHand = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RightForearmView"));
    FirstPersonInteractionHand->SetupAttachment(FirstPersonCamera);
    FirstPersonInteractionHand->SetCollisionProfileName(TEXT("NoCollision"));
    FirstPersonInteractionHand->SetGenerateOverlapEvents(false);
    FirstPersonInteractionHand->SetOnlyOwnerSee(true);
    FirstPersonInteractionHand->SetCastShadow(false);
    FirstPersonInteractionHand->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
    FirstPersonInteractionHand->SetVisibility(false);

    static ConstructorHelpers::FObjectFinder<UStaticMesh> Inmate(
        TEXT("/Game/Prison/Characters/FirstPersonInteractions/Forearms/Inmate_RightForearm"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Mischief(
        TEXT("/Game/Prison/Characters/FirstPersonInteractions/Forearms/Mischief_RightForearm"));
    InmateInteractionHandMesh = Inmate.Object;
    MischiefInteractionHandMesh = Mischief.Object;
}

void AGlistCharacter::RefreshFirstPersonInteractionHand()
{
    FirstPersonInteractionHand->SetStaticMesh(CharacterVariant == 1 ? MischiefInteractionHandMesh : InmateInteractionHandMesh);
    FirstPersonInteractionHand->SetMaterial(0, GetMesh()->GetMaterial(0));
}

void AGlistCharacter::PlayInteractionGesture(const FVector& Target)
{
    InteractionTarget = Target;
    InteractionGestureTime = 0.f;
}

void AGlistCharacter::MulticastInteractionGesture_Implementation(FVector_NetQuantize Target)
{
    PlayInteractionGesture(Target);
}

float AGlistCharacter::GetInteractionReach() const
{
    if (PullUpBar || IsSleeping()) return 0.f;
    return FMath::SmoothStep(0.f, .14f, InteractionGestureTime)
        * (1.f - FMath::SmoothStep(.18f, GestureDuration, InteractionGestureTime));
}

void AGlistCharacter::UpdateInteractionGesture(float DeltaSeconds)
{
    InteractionGestureTime = FMath::Min(GestureDuration, InteractionGestureTime + DeltaSeconds);
    const float Reach = GetInteractionReach();
    const bool bVisible = IsLocallyControlled() && bFirstPerson && Reach > UE_KINDA_SMALL_NUMBER
        && FirstPersonInteractionHand->GetStaticMesh();
    FirstPersonInteractionHand->SetVisibility(bVisible);
    if (!bVisible) return;

    const FVector Offset = FirstPersonCamera->GetComponentTransform().InverseTransformPosition(InteractionTarget);
    const float Side = FMath::Clamp(Offset.Y / FMath::Max(Offset.X, 30.0), -.6, .6);
    const float Height = FMath::Clamp(Offset.Z / FMath::Max(Offset.X, 30.0), -.45, .45);
    FirstPersonInteractionHand->SetRelativeLocation(
        FVector(3 + 15 * Reach, 24 + (Side * 17 - 8) * Reach, -49 + (24 + Height * 16) * Reach));
    const FRotator Aim(10 + (12 + Height * 18) * Reach, -8 + (Side * 22 - 7) * Reach, 6);
    FirstPersonInteractionHand->SetRelativeRotation(Aim.Quaternion() * FRotator(0, 90, 0).Quaternion());
}
