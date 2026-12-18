#include "GlistCrouchTestProbe.h"
#include "GlistCharacter.h"
#include "GlistAnimInstance.h"
#include "GlistMovementComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
AGlistCrouchTestProbe::AGlistCrouchTestProbe()
{
    PrimaryActorTick.bCanEverTick=true;Camera=CreateDefaultSubobject<UCameraComponent>(TEXT("Review"));SetRootComponent(Camera);Camera->SetAutoActivate(false);
}
void AGlistCrouchTestProbe::BeginPlay(){Super::BeginPlay();SetActorTickEnabled(FParse::Param(FCommandLine::Get(),TEXT("GlistCrouchTest"))||FParse::Param(FCommandLine::Get(),TEXT("GlistSpawnOnly")));}
void AGlistCrouchTestProbe::Finish(bool Pass,const TCHAR* Reason)
{
    UE_LOG(LogTemp,Display,TEXT("GLIST_CROUCH_TEST result=%s reason=%s directions=%d remote=%d net=%d"),Pass?TEXT("PASS"):TEXT("FAIL"),Reason,Directions,bRemoteCrouch,GetNetMode());bDone=true;
    if(!FParse::Param(FCommandLine::Get(),TEXT("GlistTestKeepAlive")))FPlatformMisc::RequestExitWithStatus(false,Pass?0:1);
}
void AGlistCrouchTestProbe::Tick(float Dt)
{
    Super::Tick(Dt);if(bDone)return;Total+=Dt;
    if(Total>45){Finish(false,TEXT("timeout"));return;}
    auto* PC=UGameplayStatics::GetPlayerController(GetWorld(),0);auto* C=PC?Cast<AGlistCharacter>(PC->GetPawn()):nullptr;
    if(!C||!PC->IsLocalController())return;
    auto* Move=CastChecked<UGlistMovementComponent>(C->GetCharacterMovement());auto* Anim=Cast<UGlistAnimInstance>(C->GetMesh()->GetAnimInstance());if(!Anim)return;
    if(!bSpawnChecked)
    {
        // The autonomous proxy receives its initial movement mode after possession.
        // Its first pose must stay grounded while that initial packet is pending.
        if(GetNetMode()==NM_Client&&!Move->IsMovingOnGround()&&Total<2.f&&!Anim->bFalling)return;
        UE_LOG(LogTemp,Display,TEXT("GLIST_SPAWN_CHECK grounded=%d floor=%.3f fallingPose=%d location=%s"),Move->IsMovingOnGround(),Move->CurrentFloor.GetDistanceToFloor(),Anim->bFalling,*C->GetActorLocation().ToString());
        if(!Move->IsMovingOnGround()||Move->CurrentFloor.GetDistanceToFloor()>3.f||Anim->bFalling){Finish(false,TEXT("spawn_floating_or_air_pose"));return;}
        bSpawnChecked=true;
        if(FParse::Param(FCommandLine::Get(),TEXT("GlistSpawnOnly"))){Finish(true,TEXT("main_map_spawn_immediate_grounded_pose"));return;}
    }
    for(TActorIterator<AGlistCharacter> It(GetWorld());It;++It)if(*It!=C&&!It->IsLocallyControlled())
        if(auto* Remote=Cast<UGlistAnimInstance>(It->GetMesh()->GetAnimInstance()))bRemoteCrouch|=It->bIsCrouched&&Remote->bCrouched;
    if(!bReady)
    {
        if(GetNetMode()!=NM_Standalone){int32 Count=0;for(TActorIterator<AGlistCharacter> It(GetWorld());It;++It)++Count;if(Count<2)return;}
        C->GetCharacterMovement()->AddTickPrerequisiteActor(this);PC->SetControlRotation(FRotator::ZeroRotator);StandingEye=C->FirstPersonCamera->GetComponentLocation().Z;bReady=true;Timer=0;
    }
    Timer+=Dt;
    auto Key=[&](bool Held){PC->InputKey(FInputKeyParams(EKeys::LeftControl,Held?IE_Pressed:IE_Released,Held?1.:0.));};
    auto Next=[&]{++Phase;Timer=0;bShot=false;};
    const bool Visual=FParse::Param(FCommandLine::Get(),TEXT("GlistCrouchVisual"));
    if(Visual)
    {
        const float Floor=Move->CurrentFloor.IsWalkableFloor()?Move->CurrentFloor.HitResult.ImpactPoint.Z:0.f;
        SetActorLocation(C->GetActorLocation()+FVector(250,-320,Floor+150-C->GetActorLocation().Z));SetActorRotation((C->GetActorLocation()+FVector(0,0,-10)-GetActorLocation()).Rotation());Camera->SetActive(true);PC->SetViewTarget(this);C->GetMesh()->SetOwnerNoSee(false);
        if(!bShot&&Timer>.45f){bShot=true;FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("CrouchRepair")/FString::Printf(TEXT("Crouch_%02d.png"),Phase),false,false);}
    }
    if(Phase==0&&Timer>.7f){Key(true);Next();return;}
    if(Phase==1&&Timer>.6f)
    {
        if(!C->bIsCrouched||!Anim->bCrouched||Anim->GetCurrentStateName(Anim->GetStateMachineIndex(TEXT("Movement")))!=TEXT("Crouched")||FMath::Abs(C->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()-70.f)>1.f||C->FirstPersonCamera->GetRelativeLocation().Z>36.f){Finish(false,TEXT("Ctrl_crouch_capsule_pose_or_camera"));return;}
        UE_LOG(LogTemp,Display,TEXT("GLIST_CROUCH_POSE idle floor=%f eyeDrop=%f"),Move->CurrentFloor.GetDistanceToFloor(),StandingEye-C->FirstPersonCamera->GetComponentLocation().Z);Next();return;
    }
    if(Phase>=2&&Phase<=5)
    {
        if(Phase==2)C->MoveForward(1);if(Phase==3)C->MoveForward(-1);if(Phase==4)C->MoveRight(-1);if(Phase==5)C->MoveRight(1);
        if(Timer>1.3f)
        {
            const float Speed=C->GetVelocity().Size2D();const float Sole=FMath::Min(C->GetMesh()->GetSocketLocation(TEXT("mixamorig_LeftFoot")).Z,C->GetMesh()->GetSocketLocation(TEXT("mixamorig_RightFoot")).Z)-Anim->SoleHeight-Move->CurrentFloor.HitResult.ImpactPoint.Z;
            UE_LOG(LogTemp,Display,TEXT("GLIST_CROUCH_DIRECTION phase=%d speed=%.2f sole=%.2f state=%s"),Phase,Speed,Sole,*Anim->GetCurrentStateName(Anim->GetStateMachineIndex(TEXT("Movement"))).ToString());
            if(!C->bIsCrouched||FMath::Abs(Speed-45.f)>3||Anim->GetCurrentStateName(Anim->GetStateMachineIndex(TEXT("Movement")))!=TEXT("Crouched")||!FMath::IsFinite(Sole)||Sole< -8.f||Sole>15.f){Finish(false,TEXT("direction_speed_pose_or_ground_contact"));return;}
            Directions|=1<<(Phase-2);Next();return;
        }
    }
    if(Phase==6){C->MoveForward(1);C->MoveRight(1);if(Timer>.8f){if(C->GetVelocity().Size2D()>46){Finish(false,TEXT("diagonal_boost"));return;}Key(false);Next();}return;}
    if(Phase==7&&Timer>.6f)
    {
        if(C->bIsCrouched||Anim->bCrouched||FMath::Abs(C->FirstPersonCamera->GetRelativeLocation().Z-66.f)>1.f){Finish(false,TEXT("Ctrl_release_or_camera_restore"));return;}
        if(GetNetMode()!=NM_Standalone){Finish(Directions==15&&bRemoteCrouch,TEXT("Ctrl_four_directions_camera_and_replicated_stance"));return;}
        Key(true);Next();return;
    }
    if(Phase==8&&Timer>.3f){C->SetActorLocation(FVector(3000,0,72.15),false,nullptr,ETeleportType::TeleportPhysics);Key(false);Next();return;}
    if(Phase==9&&Timer>.5f){if(!C->bIsCrouched){Finish(false,TEXT("stood_through_low_ceiling"));return;}C->SetActorLocation(FVector(3400,0,72.15),false,nullptr,ETeleportType::TeleportPhysics);Next();return;}
    if(Phase==10&&Timer>.6f){Finish(!C->bIsCrouched&&Directions==15,TEXT("spawn_grounded_Ctrl_four_directions_diagonal_camera_ceiling_clearance"));return;}
}
