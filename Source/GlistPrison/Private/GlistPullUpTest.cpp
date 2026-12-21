#include "GlistCrouchTestProbe.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GlistAnimInstance.h"
#include "GlistCharacter.h"
#include "GlistMovementComponent.h"
#include "GlistPullUpBar.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

void AGlistCrouchTestProbe::TestPullUp(float DeltaSeconds, APlayerController& Controller, AGlistCharacter& Player)
{
    TActorIterator<AGlistPullUpBar> It(GetWorld());
    if (!It)
    {
        Finish(false, TEXT("pull_up_bar_missing"));
        return;
    }
    AGlistPullUpBar& Bar = **It;
    auto* Move = CastChecked<UGlistMovementComponent>(Player.GetCharacterMovement());
    const auto Key = [&](FKey Button, bool bDown)
    {
        Controller.InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
    };
    const auto Tap = [&](FKey Button)
    {
        Key(Button, true);
        Key(Button, false);
    };

    Timer += DeltaSeconds;
    if (Phase == 0)
    {
        const FVector Approach = Bar.GetActorForwardVector() * 110.f;
        if (GetNetMode() == NM_Client)
        {
            if (FVector::DistSquared2D(Player.GetActorLocation(), Bar.GetUseLocation() + Approach) > FMath::Square(25.f)
                || !Move->IsMovingOnGround())
                return;
        }
        else
        {
            Player.SetActorLocation(Bar.GetUseLocation() + Approach + FVector(0, 0, 25), false, nullptr, ETeleportType::TeleportPhysics);
            Move->StopMovementImmediately();
            Move->SettleInitialFloor();
        }
        Controller.SetControlRotation((-Approach).Rotation());
        ++Phase;
        Timer = 0.f;
        return;
    }
    if (Phase == 1 && Timer > .22f && !bReady)
    {
        bReady = true;
        if (Player.CharacterVariant == 0 && GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("PullUp/Interaction.png"), true, false);
    }
    if (Phase == 1 && Timer > .65f)
    {
        const auto* Capsule = Player.GetCapsuleComponent();
        const FVector Axis = Bar.GetActorForwardVector() * 60.f;
        const FVector Center(Bar.GetActorLocation().X, Bar.GetActorLocation().Y, Player.GetActorLocation().Z);
        const FCollisionQueryParams Query(SCENE_QUERY_STAT(PullUpClearanceTest), false, &Player);
        const auto Cross = [&](const FVector& FromCenter)
        {
            FHitResult Hit;
            GetWorld()->SweepSingleByProfile(Hit, Center + FromCenter + Axis, Center + FromCenter - Axis, FQuat::Identity,
                Capsule->GetCollisionProfileName(), Capsule->GetCollisionShape(), Query);
            return Hit;
        };
        const FHitResult Passage = Cross(FVector::ZeroVector);
        const FHitResult Post = Cross(Bar.GetActorRightVector() * 82.f);
        if (Passage.bBlockingHit || Post.GetActor() != Bar.GetAttachParentActor())
        {
            UE_LOG(LogTemp, Display, TEXT("GLIST_PULLUP_COLLISION passage=%s post=%s"),
                *GetNameSafe(Passage.GetActor()), *GetNameSafe(Post.GetActor()));
            Finish(false, TEXT("pull_up_collision_does_not_match_frame"));
            return;
        }
        UE_LOG(LogTemp, Display, TEXT("GLIST_PULLUP_APPROACH player=%s view=%s floor=%d can_use=%d"),
            *Player.GetActorLocation().ToString(), *Controller.GetControlRotation().ToString(),
            Move->IsMovingOnGround(), Bar.CanUse(Player, Controller.GetControlRotation()));
        Tap(EKeys::E);
        ++Phase;
        Timer = 0.f;
        return;
    }
    if (Phase == 2 && Timer > .65f)
    {
        const auto* Anim = Cast<UGlistAnimInstance>(Player.GetMesh()->GetAnimInstance());
        if (Player.GetPullUpBar() != &Bar || Move->MovementMode != MOVE_None || !Anim || !Anim->bOnPullUpBar)
        {
            UE_LOG(LogTemp, Display, TEXT("GLIST_PULLUP_MOUNT active=%d mode=%d anim=%s hang=%d"),
                Player.GetPullUpBar() == &Bar, Move->MovementMode.GetValue(), *GetPathNameSafe(Anim), Anim && Anim->bOnPullUpBar);
            if (Timer > 2.f) Finish(false, TEXT("could_not_mount_or_play_hang"));
            return;
        }
        const double LeftError = FVector::Dist(Player.GetMesh()->GetBoneLocation(TEXT("mixamorig_LeftHand")), Bar.GetGripPoint(Player, false));
        const double RightError = FVector::Dist(Player.GetMesh()->GetBoneLocation(TEXT("mixamorig_RightHand")), Bar.GetGripPoint(Player, true));
        UE_LOG(LogTemp, Display, TEXT("GLIST_PULLUP_GRIP variant=%d left=%.2f right=%.2f"), Player.CharacterVariant, LeftError, RightError);
        if (FMath::Max(LeftError, RightError) > 4.)
        {
            Finish(false, TEXT("hands_miss_crossbar"));
            return;
        }
        for (const TCHAR* Side : {TEXT("Left"), TEXT("Right")})
        {
            const auto Joint = [&](int32 Index)
            {
                return Player.GetMesh()->GetBoneLocation(FName(*FString::Printf(TEXT("mixamorig_%sHandMiddle%d"), Side, Index)));
            };
            const FVector First = Joint(1), Second = Joint(2), Third = Joint(3);
            const FVector Wrist = Player.GetMesh()->GetBoneLocation(FName(*FString::Printf(TEXT("mixamorig_%sHand"), Side)));
            const double Bend = FVector::DotProduct((First - Wrist).GetSafeNormal(), (Third - Second).GetSafeNormal());
            const double Radius = FVector::VectorPlaneProject(Third - Bar.GetActorLocation(), Bar.GetActorRightVector()).Size();
            UE_LOG(LogTemp, Display, TEXT("GLIST_PULLUP_FINGERS variant=%d side=%s bend=%.3f drop=%.2f radius=%.2f"),
                Player.CharacterVariant, Side, Bend, First.Z - Third.Z, Radius);
            if (Bend > .82 || First.Z - Third.Z < 1.f || Radius > 8.)
            {
                Finish(false, TEXT("fingers_remain_straight"));
                return;
            }
        }
        Key(EKeys::LeftMouseButton, true);
        Tap(EKeys::SpaceBar);
        ++Phase;
        Timer = 0.f;
        return;
    }
    if (Phase == 3 && Timer > .45f)
    {
        if (Bar.GetProgress() > 0.f)
        {
            Finish(false, TEXT("pull_up_progressed_without_both_mouse_buttons"));
            return;
        }
        Key(EKeys::RightMouseButton, true);
        ++Phase;
        Timer = .22f;
        return;
    }
    if (Phase == 4)
    {
        if (!bShot && Bar.GetProgress() > .95f)
        {
            bShot = true;
            const double HeadAboveBar = Player.GetMesh()->GetBoneLocation(TEXT("mixamorig_Head")).Z - Bar.GetActorLocation().Z;
            const double LeftError = FVector::Dist(Player.GetMesh()->GetBoneLocation(TEXT("mixamorig_LeftHand")), Bar.GetGripPoint(Player, false));
            const double RightError = FVector::Dist(Player.GetMesh()->GetBoneLocation(TEXT("mixamorig_RightHand")), Bar.GetGripPoint(Player, true));
            UE_LOG(LogTemp, Display, TEXT("GLIST_PULLUP_TOP variant=%d z=%.2f left=%.2f right=%.2f"), Player.CharacterVariant, HeadAboveBar, LeftError, RightError);
            if (HeadAboveBar < 5. || FMath::Max(LeftError, RightError) > 4.)
            {
                Finish(false, TEXT("top_pose_misses_crossbar"));
                return;
            }
            if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
            {
                const bool bCloseUp = FParse::Param(FCommandLine::Get(), TEXT("GlistPullUpGripReview"));
                if (bCloseUp)
                {
                    const FVector Hand = Bar.GetGripPoint(Player, true);
                    const FVector View = Hand + Player.GetActorForwardVector() * 55.f + Player.GetActorRightVector() * 25.f + FVector(0, 0, 24);
                    SetActorLocationAndRotation(View, (Hand - View).Rotation());
                    Camera->SetActive(true);
                    Camera->SetFieldOfView(45.f);
                    Controller.SetViewTarget(this);
                }
                if (!bCloseUp)
                    FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("PullUp/Updated_%d.png"), Player.CharacterVariant), true, false);
            }
        }
        if (Bar.GetRepetitions() == 1)
        {
            if (FParse::Param(FCommandLine::Get(), TEXT("GlistPullUpGripReview")))
                FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("PullUp/Grip_%d.png"), Player.CharacterVariant), true, false);
            Key(EKeys::LeftMouseButton, false);
            Key(EKeys::RightMouseButton, false);
            ++Phase;
            Timer = 0.f;
        }
        else if (Timer >= .21f)
        {
            Tap(EKeys::SpaceBar);
            Timer = 0.f;
        }
        return;
    }
    if (Phase == 5 && Timer > 1.1f)
    {
        if (!bShot || Bar.GetProgress() > .02f || Bar.GetRepetitions() != 1 || Player.GetPullUpBar() != &Bar)
        {
            Finish(false, TEXT("pull_up_did_not_return_to_hang"));
            return;
        }
        Tap(EKeys::E);
        ++Phase;
        Timer = 0.f;
        return;
    }
    if (Phase == 6 && Timer > 1.1f)
    {
        Controller.SetViewTarget(&Player);
        Finish(!Player.GetPullUpBar() && Move->IsMovingOnGround() && Player.bFirstPerson, TEXT("pull_up_full_input_cycle"));
    }
}
