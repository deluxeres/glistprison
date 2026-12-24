#include "GlistCrouchTestProbe.h"
#include "GlistCharacter.h"
#include "GlistAnimInstance.h"
#include "GlistMovementComponent.h"
#include "GlistControlsHUD.h"
#include "GlistGameplaySettings.h"
#include "GlistPullUpBar.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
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
void AGlistCrouchTestProbe::BeginPlay(){Super::BeginPlay();SetActorTickEnabled(FParse::Param(FCommandLine::Get(),TEXT("GlistCrouchTest"))||FParse::Param(FCommandLine::Get(),TEXT("GlistSpawnOnly"))||FParse::Param(FCommandLine::Get(),TEXT("GlistStaminaTest"))||FParse::Param(FCommandLine::Get(),TEXT("GlistPullUpTest"))||FParse::Param(FCommandLine::Get(),TEXT("GlistBenchPressTest")));}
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
    const bool ReplacementTest=FParse::Param(FCommandLine::Get(),TEXT("GlistMischiefTest"));
    if(ReplacementTest&&C->CharacterVariant!=1){C->SelectCharacter(1);return;}
    if (FParse::Param(FCommandLine::Get(), TEXT("GlistBenchPressTest")))
    {
        TestBenchPress(Dt, *PC, *C);
        return;
    }
    if (FParse::Param(FCommandLine::Get(), TEXT("GlistPullUpTest")))
    {
        TestPullUp(Dt, *PC, *C);
        return;
    }
    auto* Move=CastChecked<UGlistMovementComponent>(C->GetCharacterMovement());auto* Anim=Cast<UGlistAnimInstance>(C->GetMesh()->GetAnimInstance());
    if(!Anim)
    {
        if(ReplacementTest&&Total>2.f){UE_LOG(LogTemp,Error,TEXT("GLIST_MISCHIEF_NO_ANIM mesh=%s class=%s instance=%s"),*GetPathNameSafe(C->GetMesh()->GetSkeletalMeshAsset()),*GetPathNameSafe(C->GetMesh()->GetAnimClass()),*GetPathNameSafe(C->GetMesh()->GetAnimInstance()));Finish(false,TEXT("missing_replacement_anim_instance"));}
        return;
    }
    if(!bSpawnChecked)
    {
        // The autonomous proxy receives its initial movement mode after possession.
        // Its first pose must stay grounded while that initial packet is pending.
        if(GetNetMode()==NM_Client&&!Move->IsMovingOnGround()&&Total<2.f&&!Anim->bFalling)return;
        UE_LOG(LogTemp,Display,TEXT("GLIST_SPAWN_CHECK grounded=%d floor=%.3f fallingPose=%d location=%s"),Move->IsMovingOnGround(),Move->CurrentFloor.GetDistanceToFloor(),Anim->bFalling,*C->GetActorLocation().ToString());
        if(!Move->IsMovingOnGround()||Move->CurrentFloor.GetDistanceToFloor()>3.f||Anim->bFalling){Finish(false,TEXT("spawn_floating_or_air_pose"));return;}
        bSpawnChecked=true;
        if(ReplacementTest)
        {
            const FVector Upright=C->GetMesh()->GetSocketLocation(TEXT("mixamorig_Head"))-C->GetMesh()->GetSocketLocation(TEXT("mixamorig_Hips"));
            const bool Correct=C->GetMesh()->GetSkeletalMeshAsset()&&C->GetMesh()->GetSkeletalMeshAsset()->GetPathName().Contains(TEXT("/Mischief/"))&&Upright.GetSafeNormal().Z>.9f;
            UE_LOG(LogTemp,Display,TEXT("GLIST_MISCHIEF_SPAWN model=%s anim=%s upright=%.4f"),*GetPathNameSafe(C->GetMesh()->GetSkeletalMeshAsset()),*GetPathNameSafe(Anim->GetClass()),Upright.GetSafeNormal().Z);
            if(!Correct){Finish(false,TEXT("replacement_model_or_upright_pose"));return;}
        }
        if(FParse::Param(FCommandLine::Get(),TEXT("GlistSpawnOnly"))){Finish(true,TEXT("main_map_spawn_immediate_grounded_pose"));return;}
    }
    if(FParse::Param(FCommandLine::Get(),TEXT("GlistStanceInterruptTest")))
    {
        if(!bReady){Move->AddTickPrerequisiteActor(this);bReady=true;Timer=0;}
        Timer+=Dt;
        auto Key=[&](bool Held){PC->InputKey(FInputKeyParams(EKeys::LeftControl,Held?IE_Pressed:IE_Released,Held?1.:0.));};
        auto Next=[&]{++Phase;Timer=0;};
        if(Phase==0&&Timer>.3f){Key(true);Next();}
        else if(Phase==1&&Timer>.6f){Key(false);Next();}
        else if(Phase==2&&Timer>.1f){C->Jump();Next();}
        else if(Phase==3&&Timer>.1f)
        {
            const FName State=Anim->GetCurrentStateName(Anim->GetStateMachineIndex(TEXT("Movement")));
            UE_LOG(LogTemp,Display,TEXT("GLIST_STANCE_JUMP state=%s rising=%d crouched=%d"),*State.ToString(),Anim->bRising,C->bIsCrouched);
            if(State!=TEXT("JumpRise")||!Anim->bRising||C->bIsCrouched){Finish(false,TEXT("jump_delayed_by_standing_transition"));return;}
            C->StopJumping();Next();
        }
        else if(Phase==4&&Timer>1.f){Finish(Move->IsMovingOnGround()&&!C->bIsCrouched,TEXT("jump_interrupts_crouch_exit_then_lands"));}
        return;
    }
    if(FParse::Param(FCommandLine::Get(),TEXT("GlistStaminaTest")))
    {
        if(!bReady)
        {
            Move->AddTickPrerequisiteActor(this);PC->SetControlRotation(FRotator::ZeroRotator);
            UGlistGameplaySettings::Get()->bHUD=true;UGlistGameplaySettings::Get()->bTutorials=false;
            if(!Cast<AGlistControlsHUD>(PC->GetHUD()))PC->ClientSetHUD(AGlistControlsHUD::StaticClass());
            Camera->SetActive(true);PC->SetViewTarget(this);C->GetMesh()->SetOwnerNoSee(false);
            Timer=0;bReady=true;
        }
        SetActorLocation(C->GetActorLocation()+FVector(-180,-360,100));
        SetActorRotation((C->GetActorLocation()+FVector(0,0,20)-GetActorLocation()).Rotation());
        Timer+=Dt;
        if(Phase==0)
        {
            C->RequestSprint(true);C->MoveForward(1);
            if(Timer>4&&!bShot){bShot=true;FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("StaminaHalf.png"),true,false);}
            if(C->bStaminaExhausted||Timer>10.f)
            {
                const bool Exhausted=C->Stamina<5.f&&!C->CanSprint()&&C->bStaminaExhausted&&Move->GetMaxSpeed()<=Move->GetWalkSpeed()+1;
                UE_LOG(LogTemp,Display,TEXT("GLIST_STAMINA_EXHAUST value=%.2f speed=%.2f blocked=%d"),C->Stamina,C->GetVelocity().Size2D(),!C->CanSprint());
                if(!Exhausted){Finish(false,TEXT("stamina_did_not_exhaust_or_limit_sprint"));return;}
                const float Before=C->Stamina;C->SelectCharacter(0);C->SelectCharacter(1);
                if(!FMath::IsNearlyEqual(Before,C->Stamina)){Finish(false,TEXT("skin_switch_reset_stamina"));return;}
                C->RequestSprint(false);Move->StopMovementImmediately();Phase=1;Timer=0;bShot=false;
            }
        }
        else if(Phase==1)
        {
            C->RequestSprint(false);
            if(Timer>.5f&&Timer<.9f&&(C->Stamina<=0||C->CanSprint())){Finish(false,TEXT("recovery_or_exhaustion_hysteresis_failed"));return;}
            if(Timer>5.4f&&!bShot){bShot=true;FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("StaminaFull.png"),true,false);}
            if(Timer>6)
            {
                if(C->GetStaminaRatio()<.999f||!C->CanSprint()){Finish(false,TEXT("standing_did_not_restore_stamina"));return;}
                Phase=2;Timer=0;
            }
        }
        else if(Phase==2)
        {
            C->RequestSprint(true);
            if(Timer>1)
            {
                const bool Pass=C->GetStaminaRatio()>.999f&&FMath::IsNearlyEqual(Anim->PlaybackRate,1.f)&&FMath::IsNearlyEqual(C->GetMesh()->GlobalAnimRateScale,1.f);
                UE_LOG(LogTemp,Display,TEXT("GLIST_STAMINA_RECOVERY value=%.2f holdingShiftCostsNothing=%d animationRate=%.2f"),C->Stamina,C->GetStaminaRatio()>.999f,Anim->PlaybackRate);
                if(!Pass){Finish(false,TEXT("idle_shift_spent_stamina_or_animation_rate_changed"));return;}
                Phase=3;Timer=0;
            }
        }
        else if(Phase==3)
        {
            C->RequestSprint(true);C->MoveForward(1);
            if(Timer>3.3f){Phase=4;Timer=0;bShot=false;C->RequestSprint(false);}
        }
        else
        {
            C->RequestSprint(false);C->MoveForward(1);
            if(Timer>.7f&&!bShot){bShot=true;StandingEye=C->Stamina;}
            if(Timer>2.7f)
            {
                const float Rate=(C->Stamina-StandingEye)/2.f;
                const bool Pass=FMath::IsNearlyEqual(Rate,C->StaminaRestorePerSecond*.7f,1.5f)&&FMath::IsNearlyEqual(C->GetVelocity().Size2D(),Move->GetWalkSpeed(),3.f);
                UE_LOG(LogTemp,Display,TEXT("GLIST_STAMINA_WALK_RECOVERY rate=%.2f expected=%.2f speed=%.2f"),Rate,C->StaminaRestorePerSecond*.7f,C->GetVelocity().Size2D());
                Finish(Pass,TEXT("sprint_exhaustion_standing_and_walking_recovery_skin_switch_and_idle_shift"));
            }
        }
        return;
    }
    if(FParse::Param(FCommandLine::Get(),TEXT("GlistSprintHeightTest")))
    {
        if(!bReady){Move->AddTickPrerequisiteActor(this);PC->SetControlRotation(FRotator::ZeroRotator);bReady=true;}
        C->RequestSprint(true);C->MoveForward(1);
        if(Total>2.f)
        {
            const float Speed=C->GetVelocity().Size2D();const FVector Scale=C->GetActorScale3D();
            const bool Pass=FMath::IsNearlyEqual(Speed,Move->GetSprintSpeed(),2.f)&&Scale.Equals(FVector(1.09f),.0001f)&&
                FMath::IsNearlyEqual(C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(),90.f*1.09f,.01f)&&
                FMath::IsNearlyEqual(Anim->PlaybackRate,1.f)&&FMath::IsNearlyEqual(C->GetMesh()->GlobalAnimRateScale,1.f)&&Move->IsMovingOnGround();
            UE_LOG(LogTemp,Display,TEXT("GLIST_SPRINT_HEIGHT speed=%.2f scale=%.4f capsule=%.2f animationRate=%.2f floor=%.2f result=%s"),
                Speed,Scale.Z,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(),Anim->PlaybackRate,Move->CurrentFloor.GetDistanceToFloor(),Pass?TEXT("PASS"):TEXT("FAIL"));
            Finish(Pass,TEXT("sprint_height_plus_9_original_animation_rate"));
        }
        return;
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
        if(!bShot&&Timer>.45f){bShot=true;FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/(ReplacementTest?TEXT("MischiefReview"):TEXT("CrouchRepair"))/FString::Printf(TEXT("Crouch_%02d.png"),Phase),false,false);}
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
            if(!C->bIsCrouched||FMath::Abs(Speed-Move->GetCrouchSpeed())>3||Anim->GetCurrentStateName(Anim->GetStateMachineIndex(TEXT("Movement")))!=TEXT("Crouched")||!FMath::IsFinite(Sole)||Sole< -8.f||Sole>15.f){Finish(false,TEXT("direction_speed_pose_or_ground_contact"));return;}
            Directions|=1<<(Phase-2);Next();return;
        }
    }
    if(Phase==6){C->MoveForward(1);C->MoveRight(1);if(Timer>.8f){if(C->GetVelocity().Size2D()>Move->GetCrouchSpeed()+1.f){Finish(false,TEXT("diagonal_boost"));return;}Key(false);Next();}return;}
    if(Phase==7&&Timer>.6f)
    {
        if(C->bIsCrouched||Anim->bCrouched||FMath::Abs(C->FirstPersonCamera->GetRelativeLocation().Z-66.f)>1.f){Finish(false,TEXT("Ctrl_release_or_camera_restore"));return;}
        if(GetNetMode()!=NM_Standalone){Finish(Directions==15&&bRemoteCrouch,TEXT("Ctrl_four_directions_camera_and_replicated_stance"));return;}
        Key(true);Next();return;
    }
    if(Phase==8&&Timer>.3f){C->SetActorLocation(FVector(3000,0,72.15),false,nullptr,ETeleportType::TeleportPhysics);Key(false);Next();return;}
    if(Phase==9&&Timer>.5f){if(!C->bIsCrouched){Finish(false,TEXT("stood_through_low_ceiling"));return;}C->SetActorLocation(FVector(3400,0,72.15),false,nullptr,ETeleportType::TeleportPhysics);Next();return;}
    if(Phase==10&&Timer>.6f)
    {
        bool Pass=!C->bIsCrouched&&Directions==15;
        if(ReplacementTest)
        {
            auto* SecondMesh=C->GetMesh()->GetSkeletalMeshAsset();auto* SecondClass=C->GetMesh()->GetAnimClass();const FVector Scale=C->GetActorScale3D();
            C->SelectCharacter(0);
            Pass&=C->CharacterVariant==0&&C->GetMesh()->GetSkeletalMeshAsset()!=SecondMesh&&C->GetMesh()->GetAnimClass()!=SecondClass&&C->GetMesh()->GetAnimInstance();
            C->SelectCharacter(1);
            Pass&=C->CharacterVariant==1&&C->GetMesh()->GetSkeletalMeshAsset()==SecondMesh&&C->GetMesh()->GetAnimClass()==SecondClass&&C->GetActorScale3D().Equals(Scale,.0001f);
            UE_LOG(LogTemp,Display,TEXT("GLIST_MISCHIEF_SWITCHBACK result=%s"),Pass?TEXT("PASS"):TEXT("FAIL"));
        }
        Finish(Pass,TEXT("spawn_grounded_Ctrl_four_directions_diagonal_camera_ceiling_clearance"));return;
    }
}
