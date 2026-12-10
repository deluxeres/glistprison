#include "GlistOrbitCameraTestProbe.h"
#include "GlistCharacter.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "Components/InputComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/PlatformMisc.h"
AGlistOrbitCameraTestProbe::AGlistOrbitCameraTestProbe(){PrimaryActorTick.bCanEverTick=true;}
void AGlistOrbitCameraTestProbe::BeginPlay(){Super::BeginPlay();SetActorTickEnabled(FParse::Param(FCommandLine::Get(),TEXT("GlistOrbitTest")));}
void AGlistOrbitCameraTestProbe::Finish(bool Pass,const TCHAR* Reason)
{
    bDone=true;
    UE_LOG(LogTemp,Display,TEXT("GLIST_ORBIT_TEST result=%s reason=%s drift=%.3f cameraError=%.3f net=%d"),Pass?TEXT("PASS"):TEXT("FAIL"),Reason,MaxBodyDrift,MaxCameraError,int32(GetNetMode()));
    FPlatformMisc::RequestExitWithStatus(false,Pass?0:1);
}
void AGlistOrbitCameraTestProbe::Tick(float Dt)
{
    Super::Tick(Dt);if(bDone)return;
    auto* PC=UGameplayStatics::GetPlayerController(GetWorld(),0);
    auto* C=PC?Cast<AGlistCharacter>(PC->GetPawn()):nullptr;
    if(!C||!PC->IsLocalController())return;
    if(bReleaseV){PC->InputKey(FInputKeyParams(EKeys::V,IE_Released,0.0));bReleaseV=false;}
    Time+=Dt;
    if(Phase==0&&Time>.5f)
    {
        if(!C->InputComponent||C->InputComponent->GetNumActionBindings()==0)return;
        if(!C->bFirstPerson||!C->FirstPersonCamera->IsActive()){Finish(false,TEXT("default_FPS"));return;}
        PC->InputKey(FInputKeyParams(EKeys::V,IE_Pressed,1.0));bReleaseV=true;
        InitialYaw=C->GetActorRotation().Yaw;Time=0;Phase=1;
    }
    else if(Phase==1)
    {
        if(Time<.2f)return;
        if(C->bFirstPerson||!C->ThirdPersonCamera->IsActive())
        {
            UE_LOG(LogTemp,Display,TEXT("GLIST_ORBIT_SWITCH first=%d active=%d local=%d bindings=%d time=%.3f"),C->bFirstPerson,C->ThirdPersonCamera->IsActive(),C->IsLocallyControlled(),C->InputComponent?C->InputComponent->GetNumActionBindings():-1,Time);
            Finish(false,TEXT("V_switch"));return;
        }
        MaxBodyDrift=FMath::Max(MaxBodyDrift,float(FMath::Abs(FMath::FindDeltaAngleDegrees(InitialYaw,C->GetActorRotation().Yaw))));
        if(Time>.1f)MaxCameraError=FMath::Max(MaxCameraError,float(FMath::Abs(FMath::FindDeltaAngleDegrees(PC->GetControlRotation().Yaw,C->ThirdPersonCamera->GetComponentRotation().Yaw))));
        PC->SetControlRotation(FRotator(-15,InitialYaw+Time*180,0));
        if(Time>2.2f)
        {
            if(MaxBodyDrift>1||MaxCameraError>8){Finish(false,TEXT("orbit_rotates_body_or_camera_locked"));return;}
            PC->SetControlRotation(FRotator(0,InitialYaw+90,0));Time=0;Phase=2;
        }
    }
    else if(Phase==2)
    {
        C->MoveForward(1);
        if(Time>1.3f)
        {
            if(FMath::Abs(FMath::FindDeltaAngleDegrees(C->GetActorRotation().Yaw,PC->GetControlRotation().Yaw))>5||C->GetVelocity().Size2D()<100){Finish(false,TEXT("camera_relative_walk"));return;}
            C->ToggleView();Time=0;Phase=3;
            PC->SetControlRotation(FRotator(0,InitialYaw-90,0));
        }
    }
    else if(Phase==3&&Time>2)
    {
        UE_LOG(LogTemp,Display,TEXT("GLIST_ORBIT_FPS first=%d active=%d actorYaw=%.2f controlYaw=%.2f turning=%d target=%.2f speed=%.2f"),C->bFirstPerson,C->FirstPersonCamera->IsActive(),C->GetActorRotation().Yaw,PC->GetControlRotation().Yaw,C->bBodyTurning,C->GetBodyTurnTarget(),C->GetVelocity().Size2D());
        // FPS intentionally retains the existing head/torso aim cone at rest.
        const bool Pass=C->bFirstPerson&&C->FirstPersonCamera->IsActive()&&FMath::Abs(FMath::FindDeltaAngleDegrees(C->GetActorRotation().Yaw,PC->GetControlRotation().Yaw))<=C->TurnInPlaceThreshold
            && FMath::Abs(FMath::FindDeltaAngleDegrees(C->GetLookRotation().Yaw,PC->GetControlRotation().Yaw))<1;
        Finish(Pass,TEXT("V_360_idle_orbit_camera_relative_walk_FPS_restored"));
    }
}
