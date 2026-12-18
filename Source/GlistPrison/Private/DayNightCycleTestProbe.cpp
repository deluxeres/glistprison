#include "DayNightCycleTestProbe.h"
#include "PerimeterNightLighting.h"
#include "GlistCharacter.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "GameFramework/WorldSettings.h"
#include "Camera/CameraComponent.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
namespace
{
bool CheckPerimeter(UWorld* World,bool bNight)
{
    if(!FParse::Param(FCommandLine::Get(),TEXT("GlistPerimeterTest")))return true;
    for(TActorIterator<APerimeterNightLighting> It(World);It;++It)
    {
        const bool Pass=FMath::IsNearlyEqual(It->GetIlluminationAlpha(),bNight?1.f:0.f,.001f)&&It->Fixtures.Num()==26&&It->GetActiveLampCount()==(bNight?26:0);
        UE_LOG(LogTemp,Display,TEXT("GLIST_PERIMETER_CHECK night=%d alpha=%.3f active=%d result=%s"),bNight,It->GetIlluminationAlpha(),It->GetActiveLampCount(),Pass?TEXT("PASS"):TEXT("FAIL"));
        return Pass;
    }
    return false;
}
}
ADayNightCycleTestProbe::ADayNightCycleTestProbe()
{
    PrimaryActorTick.bCanEverTick=true;
    Camera=CreateDefaultSubobject<UCameraComponent>(TEXT("ReviewCamera"));SetRootComponent(Camera);
    Camera->SetAutoActivate(false);
}
void ADayNightCycleTestProbe::BeginPlay()
{
    Super::BeginPlay();
    bClient=FParse::Param(FCommandLine::Get(),TEXT("GlistDayNightNetClient"));
    bServer=FParse::Param(FCommandLine::Get(),TEXT("GlistDayNightNetServer"));
    bVisual=FParse::Param(FCommandLine::Get(),TEXT("GlistDayNightVisual"));
    SetActorTickEnabled(bClient||bServer||bVisual||FParse::Param(FCommandLine::Get(),TEXT("GlistDayNightTest")));
}
void ADayNightCycleTestProbe::DayStarted(int64 Day) { if(Day>=2)++NewDays; }
void ADayNightCycleTestProbe::PhaseChanged(EDayNightPhase,EDayNightPhase Phase,int64) { SeenPhases|=1<<int32(Phase); }
void ADayNightCycleTestProbe::SetL(bool Held)
{
    bL=Held;PC->InputKey(FInputKeyParams(EKeys::L,Held?IE_Pressed:IE_Released,Held?1.:0.));
}
void ADayNightCycleTestProbe::Shot(const TCHAR* Name)
{
    if(bVisual)FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("DayNightResearch")/Name,false,false);
}
void ADayNightCycleTestProbe::Finish(bool Pass,const TCHAR* Reason)
{
    if(bFinished)return;bFinished=true;if(bL&&PC)SetL(false);
    UE_LOG(LogTemp,Display,TEXT("GLIST_DAYNIGHT_TEST result=%s role=%s reason=%s phases=%d newDays=%d"),Pass?TEXT("PASS"):TEXT("FAIL"),bClient?TEXT("client"):TEXT("host"),Reason,SeenPhases,NewDays);
    if(!bServer)FPlatformMisc::RequestExitWithStatus(false,Pass?0:1);
}
void ADayNightCycleTestProbe::RunClient(float Dt)
{
    if(GetNetMode()!=NM_Client)return;
    if(!Manager->Clock.bInitialized||!Manager->Baseline.bReady)return;
    const auto T=Manager->GetCurrentTime();
    if(Stage==0)
    {
        if(T.CycleSeconds<60&&T.Day==1)return;
        // Joining a running session must not restart day one/morning.
        StartElapsed=Manager->GetElapsedCycleTime();SetL(true);Stage=1;
        UE_LOG(LogTemp,Display,TEXT("GLIST_DAYNIGHT_LATE_JOIN day=%lld elapsed=%.3f rate=%.1f"),T.Day,StartElapsed,Manager->GetEffectiveTimeScale());
    }
    if(Manager->GetEffectiveTimeScale()>50)bSawFast=true;
    if(bSawFast&&Manager->GetEffectiveTimeScale()<1.1f)bSawSlow=true;
    if(T.Phase==EDayNightPhase::Night&&Manager->PresentedElapsed>1022&&Manager->PresentedElapsed<1138)
    {
        bSawNight=true;
        if(!CheckPerimeter(GetWorld(),true)){Finish(false,TEXT("client_perimeter_not_synchronized"));return;}
        const float Sun=Manager->Sun->GetLightComponent()->Intensity;
        if(Sun>Manager->Baseline.SunIntensity*.02f){Finish(false,TEXT("client_night_lighting_not_synchronized"));return;}
    }
    if(bSawSlow&&T.Day>=2&&bSawNight)
    {
        if(!CheckPerimeter(GetWorld(),false)){Finish(false,TEXT("client_perimeter_not_off_at_dawn"));return;}
        if(!FMath::IsNearlyEqual(GetWorld()->GetWorldSettings()->GetEffectiveTimeDilation(),1.f)){Finish(false,TEXT("client_dilation"));return;}
        Finish(true,TEXT("late_join_night_sync_and_unauthorized_L_denied"));
    }
}
void ADayNightCycleTestProbe::Tick(float Dt)
{
    Super::Tick(Dt);if(bFinished)return;Seconds+=Dt;PhaseSeconds+=Dt;
    if(Seconds>50.f){Finish(false,TEXT("timeout"));return;}
    if(!Manager)for(TActorIterator<ADayNightCycleManager> It(GetWorld());It;++It){Manager=*It;break;}
    if(!PC)PC=UGameplayStatics::GetPlayerController(GetWorld(),0);
    if(PC&&!Character)Character=Cast<AGlistCharacter>(PC->GetPawn());
    if(!Manager||!PC||!Character||!Manager->Clock.bInitialized||!Manager->Baseline.bReady)return;
    if(bClient){RunClient(Dt);return;}
    if(!HasAuthority())return;
    const auto T=Manager->GetCurrentTime();
    if(Stage==0&&Seconds>(bVisual?8.f:.6f))
    {
        Manager->OnDayStarted.AddDynamic(this,&ADayNightCycleTestProbe::DayStarted);
        Manager->OnPhaseChanged.AddDynamic(this,&ADayNightCycleTestProbe::PhaseChanged);
        if(T.Day!=1||T.Phase!=EDayNightPhase::Morning||!FMath::IsNearlyEqual(Manager->Sun->GetLightComponent()->Intensity,Manager->Baseline.SunIntensity,.0001f)){Finish(false,TEXT("authored_morning_not_preserved"));return;}
        if(bVisual){SetActorLocation(FVector(-4200,-3300,1000));SetActorRotation(FRotator(-13,38,0));Camera->SetActive(true);PC->SetViewTarget(this);}
        if(!CheckPerimeter(GetWorld(),false)){Finish(false,TEXT("perimeter_not_off_in_morning"));return;}
        if(bVisual&&FParse::Param(FCommandLine::Get(),TEXT("GlistPerimeterTest"))){SetActorLocation(FVector(-2200,-3500,450));SetActorRotation(FRotator(-8,-90,0));}
        Shot(TEXT("DayNight_Morning.png"));StartElapsed=Manager->GetElapsedCycleTime();FastWorldTime=GetWorld()->GetTimeSeconds();SetL(true);Stage=1;PhaseSeconds=0.f;return;
    }
    if(Stage==1&&PhaseSeconds>.5f)
    {
        if(!FMath::IsNearlyEqual(Manager->GetEffectiveTimeScale(),60.f)){Finish(false,TEXT("host_L_did_not_accelerate"));return;}
        FastElapsed=Manager->GetElapsedCycleTime();FastWorldTime=GetWorld()->GetTimeSeconds();Stage=2;return;
    }
    if(Stage==2)
    {
        if(!FMath::IsNearlyEqual(GetWorld()->GetWorldSettings()->GetEffectiveTimeDilation(),1.f)){Finish(false,TEXT("global_time_dilation_changed"));return;}
        const double Delta=GetWorld()->GetTimeSeconds()-FastWorldTime;
        if(Delta>1.&&FMath::Abs((Manager->GetElapsedCycleTime()-FastElapsed)/Delta-60.)>.1){Finish(false,TEXT("clock_rate_not_60x"));return;}
        if(T.Phase==EDayNightPhase::Night&&!bSawNight)
        {
            bSawNight=true;
            if(!CheckPerimeter(GetWorld(),true)){Finish(false,TEXT("perimeter_not_lit_at_night"));return;}
            if(Manager->HeightFog->GetComponent()->FogDensity<=Manager->Baseline.FogDensity||Manager->Sun->GetLightComponent()->Intensity>Manager->Baseline.SunIntensity*.01f){Finish(false,TEXT("night_sun_fog"));return;}
            Shot(TEXT("DayNight_Night.png"));
        }
        if(T.Day>=2&&T.CycleSeconds>8.)
        {
            if(NewDays!=1||SeenPhases!=15||!bSawNight){Finish(false,TEXT("phase_or_day_events"));return;}
            if(!FMath::IsNearlyEqual(Manager->Sun->GetLightComponent()->Intensity,Manager->Baseline.SunIntensity,.0001f)||!FMath::IsNearlyEqual(Manager->HeightFog->GetComponent()->FogDensity,Manager->Baseline.FogDensity,.0001f)){Finish(false,TEXT("morning_not_restored"));return;}
            if(!CheckPerimeter(GetWorld(),false)){Finish(false,TEXT("perimeter_not_off_next_morning"));return;}
            Shot(TEXT("DayNight_NextMorning.png"));SetL(false);Stage=3;PhaseSeconds=0.f;return;
        }
    }
    if(Stage==3&&PhaseSeconds>.5f)
    {
        if(!FMath::IsNearlyEqual(Manager->GetEffectiveTimeScale(),1.f)){Finish(false,TEXT("L_release_did_not_restore_rate"));return;}
        Finish(true,TEXT("authored_morning_phases_rollover_host_L_no_dilation"));
    }
}
