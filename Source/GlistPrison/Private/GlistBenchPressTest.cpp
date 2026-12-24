#include "GlistCrouchTestProbe.h"

#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GlistBenchPress.h"
#include "GlistCharacter.h"
#include "GlistMovementComponent.h"
#include "InputKeyEventArgs.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

void AGlistCrouchTestProbe::TestBenchPress(float DeltaSeconds, APlayerController& Controller, AGlistCharacter& Player)
{
    TActorIterator<AGlistBenchPress> BenchIt(GetWorld());
    if (!BenchIt)
    {
        Finish(false, TEXT("bench_press_missing"));
        return;
    }
    AGlistBenchPress& Bench = **BenchIt;
    auto* Move = CastChecked<UGlistMovementComponent>(Player.GetCharacterMovement());
    const auto Key = [&](FKey Button, bool bDown)
    {
        Controller.InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
    };
    const auto Tap = [&](FKey Button) { Key(Button, true); Key(Button, false); };
    const auto Next = [&] { ++Phase; Timer = 0.f; };
    const auto WristError = [&](bool bRight)
    {
        return FVector::Distance(Player.GetMesh()->GetBoneLocation(bRight ? TEXT("mixamorig_RightHand") : TEXT("mixamorig_LeftHand")),
            Bench.GetGripPoint(Player, bRight));
    };
    Timer += DeltaSeconds;
    if (Phase == 0)
    {
        const FVector Approach = Bench.GetActorRightVector() * 105.f + Bench.GetActorForwardVector() * 45.f;
        Player.SetActorLocation(Bench.GetUseLocation() + Approach + FVector(0, 0, 35), false, nullptr, ETeleportType::TeleportPhysics);
        Controller.SetControlRotation((-Approach).Rotation());
        Move->StopMovementImmediately();
        Move->SettleInitialFloor();
        StandingEye = Bench.GetBarCenter().Z;
        Next();
    }
    else if (Phase == 1 && Timer > .4f)
    {
        Tap(EKeys::E);
        Next();
    }
    else if (Phase == 2 && Timer > .95f)
    {
        const FVector Torso = Player.GetMesh()->GetBoneLocation(TEXT("mixamorig_Head")) - Player.GetMesh()->GetBoneLocation(TEXT("mixamorig_Hips"));
        const double ShaftOffset = FVector::Dist(Bench.GetBarCenter(), Bench.GetPressBottom());
        UE_LOG(LogTemp, Display, TEXT("GLIST_BENCH_BOTTOM variant=%d pose=%s bar=%.2f grips=%.2f/%.2f"),
            Player.CharacterVariant, *Torso.ToString(), Bench.GetBarCenter().Z, WristError(false), WristError(true));
        if (Player.GetPullUpBar() != &Bench || Move->MovementMode != MOVE_None
            || FVector::DotProduct(Torso.GetSafeNormal2D(), -Bench.GetActorForwardVector()) < .9
            || FMath::Abs(Torso.Z) > 20.f || ShaftOffset > 1.f
            || FMath::Max(WristError(false), WristError(true)) > 3.f)
        {
            Finish(false, TEXT("bench_press_bottom_pose"));
            return;
        }
        Key(EKeys::LeftMouseButton, true);
        Tap(EKeys::SpaceBar);
        Next();
    }
    else if (Phase == 3 && Timer > .45f)
    {
        if (Bench.GetProgress() > 0.f)
        {
            Finish(false, TEXT("bench_press_started_without_both_buttons"));
            return;
        }
        Key(EKeys::RightMouseButton, true);
        Next();
    }
    else if (Phase == 4)
    {
        if (!bShot && Bench.GetProgress() > .94f)
        {
            bShot = true;
            UE_LOG(LogTemp, Display, TEXT("GLIST_BENCH_TOP variant=%d bar=%.2f grips=%.2f/%.2f"),
                Player.CharacterVariant, Bench.GetBarCenter().Z, WristError(false), WristError(true));
            if (Bench.GetBarCenter().Z <= StandingEye - 45.f || FMath::Max(WristError(false), WristError(true)) > 3.f)
            {
                Finish(false, TEXT("bench_press_top_pose"));
                return;
            }
            if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
                FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("BenchPress/Bench_%d.png"), Player.CharacterVariant), true, false);
        }
        if (Bench.GetRepetitions() == 1)
        {
            Key(EKeys::LeftMouseButton, false);
            Key(EKeys::RightMouseButton, false);
            Next();
        }
        else if (Timer >= .21f)
        {
            Tap(EKeys::SpaceBar);
            Timer = 0.f;
        }
    }
    else if (Phase == 5 && Timer > .25f && !bReady)
    {
        bReady = true;
        if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("BenchPress/Count_%d.png"), Player.CharacterVariant), true, false);
    }
    else if (Phase == 5 && Timer > 1.15f)
    {
        if (!bShot || Bench.GetProgress() > .02f || Bench.GetBarCenter().Z >= StandingEye - 25.f)
        {
            Finish(false, TEXT("bench_press_did_not_lower"));
            return;
        }
        Tap(EKeys::E);
        Next();
    }
    else if (Phase == 6 && Timer > 1.f)
    {
        Finish(!Player.GetPullUpBar() && Move->IsMovingOnGround() && Player.bFirstPerson
            && FMath::Abs(Bench.GetBarCenter().Z - StandingEye) < 1.f, TEXT("bench_press_full_input_cycle"));
    }
}
