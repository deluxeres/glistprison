#include "Engine/GameViewportClient.h"
#include "UnrealClient.h"
#include "Modules/ModuleManager.h"
#include "Editor.h"
#include "LevelEditor.h"
#include "LevelEditorViewport.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "Input/Events.h"
#include "InputCoreTypes.h"
#include "Engine/World.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GlistCharacter.h"
#include "GlistLaundryWater.h"
#include "EngineUtils.h"
#include "UObject/Package.h"
#include "HAL/IConsoleManager.h"

class FGlistPlayAtViewInput final : public IInputProcessor
{
    bool bRise = false;
    bool bStartQueued = false;
    bool bPlacePlayer = false;
    float PlacementElapsed = 0.f;
    FVector PendingSpawn = FVector::ZeroVector;
    FRotator PendingRotation = FRotator::ZeroRotator;
public:
    void QueuePlay(const FVector& Position, const FRotator& Rotation)
    {
        PendingSpawn = Position;
        PendingRotation = FRotator(0, Rotation.Yaw, 0);
        bStartQueued = true;
        bRise = false;
    }

    virtual void Tick(const float DeltaTime, FSlateApplication& Slate, TSharedRef<ICursor>) override
    {
        // Let Ctrl release before starting PIE: holding it at startup can request spectator mode.
        if (bStartQueued && GEditor && !GEditor->PlayWorld && !Slate.GetModifierKeys().IsControlDown())
        {
            bStartQueued = false;
            GetMutableDefault<ULevelEditorPlaySettings>()->GameGetsMouseControl = true;
            FRequestPlaySessionParams Params;
            Params.WorldType = EPlaySessionWorldType::PlayInEditor;
            Params.DestinationSlateViewport = FModuleManager::LoadModuleChecked<FLevelEditorModule>("LevelEditor").GetFirstActiveViewport();
            // Use the ordinary Play spawn path, then place the real player after possession.
            GEditor->RequestPlaySession(Params);
            bPlacePlayer = true;
            PlacementElapsed = 0.f;
        }
        if (bPlacePlayer && GEditor)
        {
            PlacementElapsed += DeltaTime;
            UWorld* PlayWorld = GEditor->PlayWorld;
            APlayerController* PC = PlayWorld ? PlayWorld->GetFirstPlayerController() : nullptr;
            AGlistCharacter* Character = PC ? Cast<AGlistCharacter>(PC->GetPawn()) : nullptr;
            if (Character && Character->HasActorBegunPlay())
            {
                FVector Location = PendingSpawn;
                if (PlayWorld->FindTeleportSpot(Character, Location, PendingRotation))
                {
                    Character->TeleportTo(Location, PendingRotation, false, true);
                    Character->GetCharacterMovement()->StopMovementImmediately();
                    PC->SetControlRotation(PendingRotation);
                    PC->SetViewTarget(Character);
                    PC->SetInputMode(FInputModeGameOnly());
                    PC->bShowMouseCursor = false;
                    Slate.SetAllUserFocusToGameViewport();
                    UE_LOG(LogTemp, Display, TEXT("GLIST_PLAY_HERE_POSSESSED pawn=%s class=%s at=%s"),
                        *Character->GetName(), *Character->GetClass()->GetName(), *Character->GetActorLocation().ToString());
                }
                else
                {
                    UE_LOG(LogTemp, Warning, TEXT("Ctrl+O: destination is blocked; player remains at the regular start."));
                }
                bPlacePlayer = false;
            }
            else if (PlacementElapsed > 15.f)
            {
                UE_LOG(LogTemp, Error, TEXT("Ctrl+O: no possessed Glist character after starting Play."));
                bPlacePlayer = false;
            }
        }
        if (!bRise)
        {
            return;
        }
        const TSharedPtr<SWidget> Focus = Slate.GetKeyboardFocusedWidget();
        if (!GEditor || GEditor->PlayWorld || !Slate.IsActive() || !Focus || Focus->GetType() != FName("SViewport"))
        {
            bRise = false;
            return;
        }
        for (FLevelEditorViewportClient* View : GEditor->GetLevelViewportClients())
        {
            if (View && View->Viewport == GEditor->GetActiveViewport() && View->IsPerspective())
            {
                const float Speed = Slate.GetModifierKeys().IsShiftDown() ? 1050.f : 350.f;
                View->SetViewLocation(View->GetViewLocation() + FVector(0,0,Speed * FMath::Min(DeltaTime,.1f)));
                View->Invalidate();
                break;
            }
        }
    }

    virtual bool HandleKeyUpEvent(FSlateApplication&, const FKeyEvent& Key) override
    {
        if (Key.GetKey() == EKeys::SpaceBar && bRise)
        {
            bRise = false;
            return true;
        }
        return false;
    }

    virtual bool HandleKeyDownEvent(FSlateApplication& Slate, const FKeyEvent& Key) override
    {
        if(Key.GetKey()==EKeys::Escape&&!Key.IsControlDown()&&!Key.IsAltDown()&&GEditor&&GEditor->PlayWorld)
        {
            auto* PC=GEditor->PlayWorld->GetFirstPlayerController();
            auto* User=PC?Cast<AGlistCharacter>(PC->GetPawn()):nullptr;
            auto* VP=GEditor->PlayWorld->GetGameViewport();
            if(User&&PC->IsLocalController()&&(User->IsPauseMenuOpen()||User->IsGateKeypadOpen()||(VP&&VP->Viewport&&VP->Viewport->HasFocus())))
            {
                if(!Key.IsRepeat()){if(User->IsGateKeypadOpen())User->CloseGateKeypad();else User->TogglePauseMenu();}
                return true;
            }
        }

        if (Key.GetKey() == EKeys::SpaceBar && !Key.IsControlDown() && !Key.IsAltDown()
            && GEditor && !GEditor->PlayWorld)
        {
            const TSharedPtr<SWidget> Focus = Slate.GetKeyboardFocusedWidget();
            if (Focus && Focus->GetType() == FName("SViewport"))
            {
                bRise = true;
                return true;
            }
        }
        if ((Key.GetKey() != EKeys::O && Key.GetKey() != EKeys::Zero) || !Key.IsControlDown() || Key.IsAltDown()
            || Key.IsShiftDown() || Key.IsRepeat() || !GEditor || GEditor->PlayWorld)
        {
            return false;
        }
        // Leave text fields and other editor tabs in control of their shortcuts.
        const TSharedPtr<SWidget> Focus = Slate.GetKeyboardFocusedWidget();
        if (!Focus || Focus->GetType() != FName("SViewport"))
        {
            return false;
        }
        FViewport* Viewport = GEditor->GetActiveViewport();
        if (!Viewport)
        {
            return false;
        }
        FLevelEditorViewportClient* View = nullptr;
        for (FLevelEditorViewportClient* Candidate : GEditor->GetLevelViewportClients())
        {
            if (Candidate && Candidate->Viewport == Viewport && Candidate->IsPerspective())
            {
                View = Candidate;
                break;
            }
        }
        if (!View)
        {
            return false;
        }
        UWorld* World = View->GetWorld();
        const FVector Eye = View->GetViewLocation();
        const FRotator Rotation = View->GetViewRotation();
        FCollisionQueryParams Query(SCENE_QUERY_STAT(GlistPlayAtView), false);
        FHitResult Aim;
        const bool bHit = World->LineTraceSingleByChannel(Aim, Eye,
            Eye + Rotation.Vector() * 10000.f, ECC_WorldStatic, Query);
        // Stop short of the aimed surface so a wall hit cannot put the capsule inside it.
        const FVector Target = bHit ? Aim.ImpactPoint + Aim.ImpactNormal * 42.f : Eye;
        FHitResult Floor;
        FVector Spawn;
        bool bFound = false;
        const FCollisionShape Capsule = FCollisionShape::MakeCapsule(35.f, 91.f);
        for (float Backoff : {0.f, 70.f, 140.f, 240.f})
        {
            const FVector Search = Target - FVector(Rotation.Vector().X, Rotation.Vector().Y, 0).GetSafeNormal() * Backoff;
            if (!World->LineTraceSingleByChannel(Floor, Search + FVector(0,0,45),
                Search - FVector(0,0,1500), ECC_WorldStatic, Query) || Floor.ImpactNormal.Z < .65f)
            {
                continue;
            }
            Spawn = Floor.ImpactPoint + FVector(0,0,93);
            if (!World->OverlapBlockingTestByChannel(Spawn, FQuat::Identity, ECC_Pawn, Capsule, Query))
            {
                bFound = true;
                break;
            }
        }
        if (!bFound)
        {
            UE_LOG(LogTemp, Warning, TEXT("Ctrl+O: aim at a clear floor area to start here."));
            return true;
        }
        QueuePlay(Spawn, Rotation);
        UE_LOG(LogTemp, Display, TEXT("Ctrl+O: queued character at %s"), *Spawn.ToString());
        return true;
    }
};

class FGlistPrisonEditorModule final : public IModuleInterface
{
    TSharedPtr<FGlistPlayAtViewInput> Input;
    TUniquePtr<FAutoConsoleCommand> PlayHereCommand;
    FDelegateHandle WaterMapOpened;
    static void ShowLaundryWater(const FString&,bool)
    {
        UWorld* World=GEditor?GEditor->GetEditorWorldContext().World():nullptr;
        if(!World||World->WorldType!=EWorldType::Editor||!World->GetMapName().Contains(TEXT("PrisonLayout"))||TActorIterator<AGlistLaundryWater>(World))return;
        // A preview should survive reopening the editor without saving over the owner's map.
        auto* Package=World->GetOutermost();const bool Dirty=Package->IsDirty();
        FActorSpawnParameters Params;Params.ObjectFlags|=RF_Transient;
        auto* Water=World->SpawnActor<AGlistLaundryWater>(FVector(-734,1450,0),FRotator::ZeroRotator,Params);
        if(Water){Water->SetActorLabel(TEXT("Laundry | Water preview (automatic)"));Water->SetFolderPath(TEXT("Prison/Laundry/Water"));}
        Package->SetDirtyFlag(Dirty);
        UE_LOG(LogTemp,Display,TEXT("GLIST_LAUNDRY_EDITOR_WATER %s"),Water?TEXT("READY"):TEXT("FAILED"));
    }
public:
    virtual void StartupModule() override
    {
        if (!IsRunningCommandlet() && FSlateApplication::IsInitialized())
        {
            WaterMapOpened=FEditorDelegates::OnMapOpened.AddStatic(&ShowLaundryWater);
            Input = MakeShared<FGlistPlayAtViewInput>();
            FSlateApplication::Get().RegisterInputPreProcessor(Input, 0);
            PlayHereCommand = MakeUnique<FAutoConsoleCommand>(TEXT("Glist.PlayAt"),
                TEXT("Start the regular player at X Y Z Yaw for editor checks."),
                FConsoleCommandWithArgsDelegate::CreateLambda([this](const TArray<FString>& Args)
                {
                    if (Args.Num() == 4 && GEditor && !GEditor->PlayWorld)
                    {
                        Input->QueuePlay(FVector(FCString::Atof(*Args[0]), FCString::Atof(*Args[1]), FCString::Atof(*Args[2])),
                            FRotator(0, FCString::Atof(*Args[3]), 0));
                    }
                }));
        }
    }
    virtual void ShutdownModule() override
    {
        FEditorDelegates::OnMapOpened.Remove(WaterMapOpened);
        if (Input && FSlateApplication::IsInitialized())
        {
            FSlateApplication::Get().UnregisterInputPreProcessor(Input);
        }
        PlayHereCommand.Reset();
        Input.Reset();
    }
};
IMPLEMENT_MODULE(FGlistPrisonEditorModule, GlistPrisonEditor);
