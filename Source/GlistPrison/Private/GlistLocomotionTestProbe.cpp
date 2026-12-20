#include "GlistLocomotionTestProbe.h"
#include "GlistCharacter.h"
#include "GlistAnimInstance.h"
#include "GlistMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "Components/SkeletalMeshComponent.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/PlatformMisc.h"
#include "Camera/CameraComponent.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

AGlistLocomotionTestProbe::AGlistLocomotionTestProbe()
{
    PrimaryActorTick.bCanEverTick=true;
    bReplicates=false;
    ReviewCamera=CreateDefaultSubobject<UCameraComponent>(TEXT("ReviewCamera"));SetRootComponent(ReviewCamera);ReviewCamera->SetAutoActivate(false);
}
void AGlistLocomotionTestProbe::BeginPlay()
{
    Super::BeginPlay();
    SetActorTickEnabled(FParse::Param(FCommandLine::Get(),TEXT("GlistMovementTest")));
}
void AGlistLocomotionTestProbe::Tick(float Dt)
{
    Super::Tick(Dt);
    APlayerController* PC=UGameplayStatics::GetPlayerController(GetWorld(),0);
    AGlistCharacter* C=PC && PC->IsLocalController() ? Cast<AGlistCharacter>(PC->GetPawn()) : nullptr;
    if (!C || bFinished) return;
    if(FParse::Param(FCommandLine::Get(),TEXT("GlistMischiefTest"))&&C->CharacterVariant!=1){C->SelectCharacter(1);return;}
    if (StartTime<0.f)
    {
        if (GetNetMode()!=NM_Standalone)
        {
            int32 Players=0;
            for (TActorIterator<AGlistCharacter> It(GetWorld());It;++It) ++Players;
            int32 ExpectedPlayers=2;
            FParse::Value(FCommandLine::Get(),TEXT("GlistExpectedPlayers="),ExpectedPlayers);
            if (Players<ExpectedPlayers) return;
        }
        StartTime=GetWorld()->GetTimeSeconds();
        C->GetCharacterMovement()->AddTickPrerequisiteActor(this);
        UE_LOG(LogTemp,Display,TEXT("GLIST_ANIM_ACTIVE class=%s acceleration=%.1f brake=%.1f friction=%.1f"),*C->GetMesh()->GetAnimInstance()->GetClass()->GetPathName(),C->GetCharacterMovement()->GetMaxAcceleration(),C->GetCharacterMovement()->BrakingDecelerationWalking,C->GetCharacterMovement()->BrakingFriction);
        PC->SetControlRotation(FRotator::ZeroRotator);
        if (FParse::Param(FCommandLine::Get(),TEXT("GlistThirdPerson"))) C->ToggleView();
    }
    const float T=GetWorld()->GetTimeSeconds()-StartTime;
    const bool Visual=FParse::Param(FCommandLine::Get(),TEXT("GlistMovementVisual"));
    if(Visual)
    {
        if(C->GetCharacterMovement()->IsMovingOnGround())CameraFloor=C->GetActorLocation().Z-90.f;
        const FVector Target=C->GetActorLocation()+FVector(0,0,-10);
        SetActorLocation(FVector(Target.X-40,Target.Y-380,CameraFloor+160));SetActorRotation((Target-GetActorLocation()).Rotation());
        ReviewCamera->SetActive(true);PC->SetViewTarget(this);C->GetMesh()->SetOwnerNoSee(false);
    }
    const float Durations[]={.9f,1.7f,.7f,1.5f,.7f,2.f,.7f,1.3f,1.3f,1.8f,1.6f,1.f,3.f,1.2f,1.4f,1.4f};
    const TCHAR* Names[]={TEXT("Idle"),TEXT("Walk"),TEXT("BrakeWalk"),TEXT("Diagonal"),TEXT("BrakeDiagonal"),TEXT("Run"),TEXT("BrakeRun"),TEXT("StrafeRight"),TEXT("StrafeLeft"),TEXT("Turn"),TEXT("Jump"),TEXT("Rest"),TEXT("Ramp"),TEXT("BackWalk"),TEXT("BackJump"),TEXT("RepeatJump")};
    const int32 LastPhase=FParse::Param(FCommandLine::Get(),TEXT("GlistJumpValidation"))?15:12;
    int32 Phase=0; float End=Durations[0]; while (Phase<LastPhase && T>=End) { ++Phase; End+=Durations[Phase]; }
    if (T>=End)
    {
        const bool bNetwork=GetNetMode()!=NM_Standalone;
        const auto* Movement=CastChecked<UGlistMovementComponent>(C->GetCharacterMovement());
        const bool bPass=FMath::IsFinite(MaxRampTilt) && FMath::IsFinite(MaxLean) && FMath::IsFinite(MaxIK) && FMath::Abs(MaxWalk-Movement->GetWalkSpeed())<15.f && FMath::Abs(MaxRun-Movement->GetSprintSpeed())<15.f && FMath::Abs(MaxDiagonal-Movement->GetWalkSpeed())<15.f && MaxLean>.5f && MaxIK>.8f && MaxAim>10 && bSawRise && bSawFall && bSawLand && bSawTurn && (bNetwork ? bRemoteMoving : MaxRampTilt>3.f) && (LastPhase<15||(bSawBackFlight&&bSawRepeatJump));
        UE_LOG(LogTemp,Display,TEXT("GLIST_VERIFY_SUMMARY result=%s net=%d walk=%.2f diagonal=%.2f run=%.2f lean=%.2f IK=%.2f aim=%.2f ramp=%.2f rise=%d fall=%d land=%d turn=%d remote=%d recoveryBlend=%d"),bPass && bSawRecoveryBlend ? TEXT("PASS") : TEXT("FAIL"),int32(GetNetMode()),MaxWalk,MaxDiagonal,MaxRun,MaxLean,MaxIK,MaxAim,MaxRampTilt,bSawRise,bSawFall,bSawLand,bSawTurn,bRemoteMoving,bSawRecoveryBlend);
        C->RequestSprint(false); C->StopJumping();
        UE_LOG(LogTemp,Display,TEXT("GLIST_MOTION_DETAIL jumpHeight=%.2f maxJumpPoseStep=%.2f backFlight=%d repeat=%d"),MaxJumpHeight,MaxPoseStep,bSawBackFlight,bSawRepeatJump);
        bFinished=true;
        if (!FParse::Param(FCommandLine::Get(),TEXT("GlistTestKeepAlive"))) FPlatformMisc::RequestExit(false);
        return;
    }
    C->RequestSprint(Phase==5);
    if (Phase==1 || Phase==3 || Phase==5) C->MoveForward(1.f);
    if (Phase==3 || Phase==7) C->MoveRight(1.f);
    if (Phase==8) C->MoveRight(-1.f);
    if(Phase>=13)C->MoveForward(-1.f);
    if (Phase==9 && C->GetVelocity().Size2D()<5.f) PC->SetControlRotation(FRotator(20,110,0));
    if (Phase!=PreviousPhase)
    {
        UE_LOG(LogTemp,Display,TEXT("GLIST_VERIFY_PHASE %s role=%d"),Names[Phase],int32(C->GetLocalRole()));
        if (Phase==10) C->Jump();
        if (Phase==11) C->StopJumping();
        if (Phase==12 && GetNetMode()==NM_Standalone) { C->SetActorLocation(FVector(2200,0,260),false,nullptr,ETeleportType::TeleportPhysics); PC->SetControlRotation(FRotator::ZeroRotator); }
        if(Phase==13&&GetNetMode()==NM_Standalone){C->SetActorLocation(FVector(-2000,-2000,94),false,nullptr,ETeleportType::TeleportPhysics);PC->SetControlRotation(FRotator::ZeroRotator);}
        if(Phase==14||Phase==15){C->StopJumping();C->Jump();}
        PreviousPhase=Phase;
        PhaseStart=T;ShotIndex=0;
        if(Phase==2||Phase==6){BrakeStart=C->GetActorLocation();StopDistance=0;StopTime=-1;}
        if(Phase==10||Phase==14||Phase==15){JumpBase=C->GetActorLocation().Z;bHavePose=false;}
    }
    const float Speed=C->GetVelocity().Size2D();
    const float PhaseT=T-PhaseStart;
    if(Phase==2||Phase==6)
    {
        StopDistance=FMath::Max(StopDistance,float(FVector::Dist2D(C->GetActorLocation(),BrakeStart)));
        if(Speed<5.f&&StopTime<0.f){StopTime=PhaseT;UE_LOG(LogTemp,Display,TEXT("GLIST_BRAKE phase=%s seconds=%.3f distance=%.2f"),Names[Phase],StopTime,StopDistance);}
    }
    if(Phase==10||Phase==14||Phase==15)
    {
        MaxJumpHeight=FMath::Max(MaxJumpHeight,float(C->GetActorLocation().Z-JumpBase));
        const FVector Pose=C->GetMesh()->GetSocketLocation(TEXT("mixamorig_Hips"));
        if(bHavePose&&Dt<.05f)
        {
            const float Step=FVector::Distance(Pose,PreviousPose);MaxPoseStep=FMath::Max(MaxPoseStep,Step);
            if(Step>18.f)UE_LOG(LogTemp,Display,TEXT("GLIST_POSE_STEP phase=%s t=%.3f dt=%.3f step=%.2f rootZ=%.2f capsuleZ=%.2f vz=%.2f"),Names[Phase],PhaseT,Dt,Step,Pose.Z,C->GetActorLocation().Z,C->GetVelocity().Z);
        }
        PreviousPose=Pose;bHavePose=true;
    }
    if(Visual&&(((Phase==10||Phase==14||Phase==15)&&ShotIndex<10&&PhaseT>.08f+ShotIndex*.1f)||((Phase==0||Phase==1||Phase==5||Phase==6)&&ShotIndex==0&&PhaseT>(Phase==6?.12f:.65f))))
    {
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/(FParse::Param(FCommandLine::Get(),TEXT("GlistMischiefTest"))?TEXT("MischiefReview"):TEXT("LocomotionRepair"))/FString::Printf(TEXT("Motion_%02d_%02d.png"),Phase,ShotIndex++),false,false);
    }
    if (Phase==1) MaxWalk=FMath::Max(MaxWalk,Speed);
    if (Phase==3) MaxDiagonal=FMath::Max(MaxDiagonal,Speed);
    if (Phase==5) MaxRun=FMath::Max(MaxRun,Speed);
    if (auto* Anim=Cast<UGlistAnimInstance>(C->GetMesh()->GetAnimInstance()))
    {
        if (Anim->bGround && Anim->JumpLandTime > PreviousLandingClipTime && Anim->GroundContactWeight < 1.f)
            bSawRecoveryBlend = true;
        PreviousLandingClipTime = Anim->JumpLandTime;
        MaxLean=FMath::Max(MaxLean,float(FMath::Abs(Anim->PelvisRotation.Roll)));
        MaxIK=FMath::Max(MaxIK,FMath::Max(Anim->LeftIKAlpha,Anim->RightIKAlpha));
        MaxAim=FMath::Max(MaxAim,float(FMath::Abs(Anim->HeadRotation.Yaw)/.3f));
        if (Phase==12) MaxRampTilt=FMath::Max(MaxRampTilt,FMath::Max(float(FMath::Abs(Anim->LeftFootRotation.Roll)),float(FMath::Abs(Anim->LeftFootRotation.Pitch))));
        bSawRise|=Anim->bRising; bSawFall|=Anim->bFalling; bSawLand|=Anim->bLanding; bSawTurn|=Anim->bTurnLeft || Anim->bTurnRight;
        if(Phase==14)bSawBackFlight|=Anim->bFallingBackward;
        if(Phase==15)bSawRepeatJump|=Anim->bRising;
        if (T-LastLog>.4f)
        {
            LastLog=T;
            UE_LOG(LogTemp,Display,TEXT("GLIST_VERIFY_SAMPLE phase=%s role=%d %s z=%.2f"),Names[Phase],int32(C->GetLocalRole()),*Anim->LocomotionSummary(),C->GetActorLocation().Z);
        }
    }
    for (TActorIterator<AGlistCharacter> It(GetWorld());It;++It)
    {
        if (*It==C || It->IsLocallyControlled()) continue;
        if (const auto* Remote=Cast<UGlistAnimInstance>(It->GetMesh()->GetAnimInstance()))
            bRemoteMoving|=It->GetVelocity().Size2D()>60 && Remote->Speed>40;
    }
}
