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

AGlistLocomotionTestProbe::AGlistLocomotionTestProbe()
{
    PrimaryActorTick.bCanEverTick=true;
    bReplicates=false;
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
        PC->SetControlRotation(FRotator::ZeroRotator);
        if (FParse::Param(FCommandLine::Get(),TEXT("GlistThirdPerson"))) C->ToggleView();
    }
    const float T=GetWorld()->GetTimeSeconds()-StartTime;
    const float Durations[]={.9f,1.7f,.7f,1.5f,.7f,2.f,.7f,1.3f,1.3f,1.8f,1.6f,1.f,3.f};
    const TCHAR* Names[]={TEXT("Idle"),TEXT("Walk"),TEXT("BrakeWalk"),TEXT("Diagonal"),TEXT("BrakeDiagonal"),TEXT("Run"),TEXT("BrakeRun"),TEXT("StrafeRight"),TEXT("StrafeLeft"),TEXT("Turn"),TEXT("Jump"),TEXT("Rest"),TEXT("Ramp")};
    int32 Phase=0; float End=Durations[0]; while (Phase<12 && T>=End) { ++Phase; End+=Durations[Phase]; }
    if (T>=End)
    {
        const bool bNetwork=GetNetMode()!=NM_Standalone;
        const bool bPass=FMath::IsFinite(MaxRampTilt) && FMath::IsFinite(MaxLean) && FMath::IsFinite(MaxIK) && MaxWalk>205 && MaxWalk<235 && MaxRun>435 && MaxRun<465 && MaxDiagonal>205 && MaxDiagonal<235 && MaxLean>.5f && MaxIK>.8f && MaxAim>10 && bSawRise && bSawFall && bSawLand && bSawTurn && (bNetwork ? bRemoteMoving : MaxRampTilt>3.f);
        UE_LOG(LogTemp,Display,TEXT("GLIST_VERIFY_SUMMARY result=%s net=%d walk=%.2f diagonal=%.2f run=%.2f lean=%.2f IK=%.2f aim=%.2f ramp=%.2f rise=%d fall=%d land=%d turn=%d remote=%d"),bPass ? TEXT("PASS") : TEXT("FAIL"),int32(GetNetMode()),MaxWalk,MaxDiagonal,MaxRun,MaxLean,MaxIK,MaxAim,MaxRampTilt,bSawRise,bSawFall,bSawLand,bSawTurn,bRemoteMoving);
        C->RequestSprint(false); C->StopJumping();
        bFinished=true;
        if (!FParse::Param(FCommandLine::Get(),TEXT("GlistTestKeepAlive"))) FPlatformMisc::RequestExit(false);
        return;
    }
    C->RequestSprint(Phase==5);
    if (Phase==1 || Phase==3 || Phase==5) C->MoveForward(1.f);
    if (Phase==3 || Phase==7) C->MoveRight(1.f);
    if (Phase==8) C->MoveRight(-1.f);
    if (Phase==9 && C->GetVelocity().Size2D()<5.f) PC->SetControlRotation(FRotator(20,110,0));
    if (Phase!=PreviousPhase)
    {
        UE_LOG(LogTemp,Display,TEXT("GLIST_VERIFY_PHASE %s role=%d"),Names[Phase],int32(C->GetLocalRole()));
        if (Phase==10) C->Jump();
        if (Phase==11) C->StopJumping();
        if (Phase==12 && GetNetMode()==NM_Standalone) { C->SetActorLocation(FVector(2200,0,260),false,nullptr,ETeleportType::TeleportPhysics); PC->SetControlRotation(FRotator::ZeroRotator); }
        PreviousPhase=Phase;
    }
    const float Speed=C->GetVelocity().Size2D();
    if (Phase==1) MaxWalk=FMath::Max(MaxWalk,Speed);
    if (Phase==3) MaxDiagonal=FMath::Max(MaxDiagonal,Speed);
    if (Phase==5) MaxRun=FMath::Max(MaxRun,Speed);
    if (auto* Anim=Cast<UGlistAnimInstance>(C->GetMesh()->GetAnimInstance()))
    {
        MaxLean=FMath::Max(MaxLean,float(FMath::Abs(Anim->PelvisRotation.Roll)));
        MaxIK=FMath::Max(MaxIK,FMath::Max(Anim->LeftIKAlpha,Anim->RightIKAlpha));
        MaxAim=FMath::Max(MaxAim,float(FMath::Abs(Anim->HeadRotation.Yaw)/.3f));
        if (Phase==12) MaxRampTilt=FMath::Max(MaxRampTilt,FMath::Max(float(FMath::Abs(Anim->LeftFootRotation.Roll)),float(FMath::Abs(Anim->LeftFootRotation.Pitch))));
        bSawRise|=Anim->bRising; bSawFall|=Anim->bFalling; bSawLand|=Anim->bLanding; bSawTurn|=Anim->bTurnLeft || Anim->bTurnRight;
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
