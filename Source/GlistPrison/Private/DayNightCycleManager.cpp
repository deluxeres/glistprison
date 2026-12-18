#include "DayNightCycleManager.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Net/UnrealNetwork.h"
#include "Engine/Engine.h"
#include "HAL/IConsoleManager.h"

namespace
{
#if !UE_BUILD_SHIPPING
TAutoConsoleVariable<int32> ShowDayNightDebug(TEXT("glist.DayNight.Debug"),1,TEXT("Show development day/night clock (0 hides it)."),ECVF_Default);
#endif
float Ease(double T)
{
    const float X=FMath::Clamp(float(T),0.f,1.f);
    return X*X*X*(X*(X*6.f-15.f)+10.f);
}
double Duration(const FDayNightConfiguration& C) { return FMath::Max(1.,C.DayDurationSeconds); }
}
ADayNightCycleManager::ADayNightCycleManager()
{
    PrimaryActorTick.bCanEverTick=true;
    bReplicates=true;bAlwaysRelevant=true;SetReplicateMovement(false);
    SetNetUpdateFrequency(2.f);SetMinNetUpdateFrequency(1.f);
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("CycleRoot")));
}
TArray<double> ADayNightCycleManager::PhaseBoundaries(const FDayNightConfiguration& C)
{
    const double M=FMath::Max(.01f,C.MorningMinutes),D=FMath::Max(.01f,C.DayMinutes),E=FMath::Max(.01f,C.EveningMinutes),N=FMath::Max(.01f,C.NightMinutes),A=FMath::Max(.01f,C.DawnMinutes);
    const double Unit=Duration(C)/(M+D+E+N+A);
    return {M*Unit,(M+D)*Unit,(M+D+E)*Unit,(M+D+E+N)*Unit,Duration(C)};
}
FDayNightEvaluation ADayNightCycleManager::EvaluateTime(double Elapsed,const FDayNightConfiguration& C)
{
    FDayNightEvaluation Out;
    const double Full=Duration(C),Total=FMath::Max(0.,Elapsed);
    Out.Day=FMath::FloorToInt64(Total/Full)+1;
    Out.CycleSeconds=FMath::Fmod(Total,Full);Out.NormalizedTime=float(Out.CycleSeconds/Full);
    const auto B=PhaseBoundaries(C);const double T=Out.CycleSeconds;
    Out.Phase=T<B[0]?EDayNightPhase::Morning:T<B[1]?EDayNightPhase::Day:T<B[2]?EDayNightPhase::Evening:T<B[3]?EDayNightPhase::Night:EDayNightPhase::Morning;
    if(T>=B[1]&&T<B[2])Out.NightWeight=Ease((T-B[1])/(B[2]-B[1]));
    else if(T>=B[2]&&T<B[3])Out.NightWeight=1.f;
    else if(T>=B[3])Out.NightWeight=1.f-Ease((T-B[3])/(Full-B[3]));
    return Out;
}
double ADayNightCycleManager::ServerSeconds() const
{
    const auto* State=GetWorld()->GetGameState();
    return State?State->GetServerWorldTimeSeconds():GetWorld()->GetTimeSeconds();
}
double ADayNightCycleManager::GetElapsedCycleTime() const
{
    return Clock.bInitialized?FMath::Max(0.,Clock.ElapsedAtAnchor+FMath::Max(0.,ServerSeconds()-Clock.ServerSecondsAtAnchor)*Clock.Rate):0.;
}
FDayNightEvaluation ADayNightCycleManager::GetCurrentTime() const { return EvaluateTime(GetElapsedCycleTime(),Configuration); }
bool ADayNightCycleManager::EnvironmentAvailable() const
{
    if(!Sun.Get()||!SkyLight.Get()||!SkyAtmosphere.Get()||!HeightFog.Get()||!PostProcess.Get())return false;
    for(const auto& Light:ExteriorFillLights)if(!Light.Get())return false;
    return true;
}
void ADayNightCycleManager::CaptureBaseline()
{
    check(HasAuthority());
    Baseline.SunRotation=Sun->GetActorRotation();Baseline.SunIntensity=Sun->GetLightComponent()->Intensity;
    Baseline.FillIntensities.Reset();for(const auto& Light:ExteriorFillLights)Baseline.FillIntensities.Add(Light->GetLightComponent()->Intensity);
    Baseline.SkyIntensity=SkyLight->GetLightComponent()->Intensity;
    Baseline.SkyLuminance=SkyAtmosphere->GetComponent()->SkyLuminanceFactor;
    auto* Fog=HeightFog->GetComponent();Baseline.FogDensity=Fog->FogDensity;Baseline.FogExtinction=Fog->VolumetricFogExtinctionScale;
    const auto& PP=PostProcess->Settings;
    Baseline.SceneTint=PP.SceneColorTint;Baseline.ExposureBias=PP.AutoExposureBias;
    Baseline.bOverrideSceneTint=PP.bOverride_SceneColorTint;Baseline.bOverrideExposureBias=PP.bOverride_AutoExposureBias;
    Baseline.bReady=true;
    Clock.ElapsedAtAnchor=0.;Clock.ServerSecondsAtAnchor=ServerSeconds();Clock.Rate=FMath::Clamp(Configuration.BaseTimeScale,0.f,100.f);Clock.bInitialized=true;
    LastEventElapsed=0.;LastAnchorRefresh=ServerSeconds();ForceNetUpdate();
    OnDayStarted.Broadcast(1);OnRep_State();
    UE_LOG(LogTemp,Display,TEXT("GLIST_DAYNIGHT_READY morning=authored duration=%.1f fills=%d"),Duration(Configuration),ExteriorFillLights.Num());
}
void ADayNightCycleManager::BeginPlay()
{
    Super::BeginPlay();
    // Never edit lighting in construction/editor. Capture the saved look on the authority at play start.
    if(HasAuthority()&&EnvironmentAvailable())CaptureBaseline();
}
void ADayNightCycleManager::OnRep_State()
{
    if(!Baseline.bReady||!Clock.bInitialized||!EnvironmentAvailable())return;
    if(!bPresentationInitialized){PresentedElapsed=GetElapsedCycleTime();bPresentationInitialized=true;ApplyLighting();}
    if(!bFirstSyncNotified){bFirstSyncNotified=true;OnTimeSynchronized.Broadcast();}
}
void ADayNightCycleManager::ApplyLighting()
{
    if(GetNetMode()==NM_DedicatedServer||!Baseline.bReady||!Clock.bInitialized||!EnvironmentAvailable())return;
    const auto T=EvaluateTime(HasAuthority()?GetElapsedCycleTime():PresentedElapsed,Configuration);const float W=T.NightWeight;
    auto* SunComponent=Sun->GetLightComponent();
    const double Angle=2.*PI*T.NormalizedTime;
    const FRotator Rotation=Baseline.SunRotation+FRotator(Configuration.SunPitchExcursionDegrees*FMath::Square(FMath::Sin(Angle*.5)),Configuration.SunYawExcursionDegrees*FMath::Sin(Angle),0.);
    Sun->SetActorRotation(Rotation);
    SunComponent->SetIntensity(Baseline.SunIntensity*FMath::Lerp(1.f,Configuration.NightSunMultiplier,W));
    for(int32 I=0;I<ExteriorFillLights.Num()&&I<Baseline.FillIntensities.Num();++I)
        ExteriorFillLights[I]->GetLightComponent()->SetIntensity(Baseline.FillIntensities[I]*FMath::Lerp(1.f,Configuration.NightFillMultiplier,W));
    SkyLight->GetLightComponent()->SetIntensity(Baseline.SkyIntensity*FMath::Lerp(1.f,Configuration.NightSkyLightMultiplier,W));
    SkyAtmosphere->GetComponent()->SetSkyLuminanceFactor(Baseline.SkyLuminance*FMath::Lerp(1.f,Configuration.NightSkyLuminanceMultiplier,W));
    auto* Fog=HeightFog->GetComponent();
    Fog->SetFogDensity(Baseline.FogDensity*FMath::Lerp(1.f,Configuration.NightFogMultiplier,W)+Configuration.NightFogAddition*W);
    Fog->SetVolumetricFogExtinctionScale(Baseline.FogExtinction*FMath::Lerp(1.f,Configuration.NightVolumetricExtinctionMultiplier,W));
    auto& PP=PostProcess->Settings;
    PP.bOverride_SceneColorTint=Baseline.bOverrideSceneTint||W>0.f;
    PP.SceneColorTint=W>0.f?(Baseline.bOverrideSceneTint?Baseline.SceneTint:FLinearColor::White)*FMath::Lerp(FLinearColor::White,Configuration.NightSceneTint,W):Baseline.SceneTint;
    PP.bOverride_AutoExposureBias=Baseline.bOverrideExposureBias;
    PP.AutoExposureBias=Baseline.ExposureBias+Configuration.NightExposureBiasOffset*W;
    bAppliedLighting=true;
}
void ADayNightCycleManager::DispatchEvents(double Previous,double Current)
{
    const double Full=Duration(Configuration);const auto Boundaries=PhaseBoundaries(Configuration);
    const EDayNightPhase From[]={EDayNightPhase::Morning,EDayNightPhase::Day,EDayNightPhase::Evening,EDayNightPhase::Night};
    const EDayNightPhase To[]={EDayNightPhase::Day,EDayNightPhase::Evening,EDayNightPhase::Night,EDayNightPhase::Morning};
    for(int64 Index=FMath::FloorToInt64(Previous/Full);Index<=FMath::FloorToInt64(Current/Full);++Index)
        for(int32 I=0;I<Boundaries.Num();++I)
        {
            const double At=Index*Full+Boundaries[I];
            if(At<=Previous||At>Current)continue;
            if(I==4){OnDayStarted.Broadcast(Index+2);UE_LOG(LogTemp,Display,TEXT("GLIST_DAYNIGHT_NEW_DAY %lld"),Index+2);}
            else {OnPhaseChanged.Broadcast(From[I],To[I],Index+1);UE_LOG(LogTemp,Display,TEXT("GLIST_DAYNIGHT_PHASE day=%lld phase=%d"),Index+1,int32(To[I]));}
        }
}
bool ADayNightCycleManager::IsDebugAuthorized(const APlayerController* PC) const
{
#if !UE_BUILD_SHIPPING
    if(!PC||PC->GetWorld()!=GetWorld()||!bEnableDebugAcceleration)return false;
    if(PC->IsLocalController()&&GetNetMode()!=NM_DedicatedServer)return true;
    const auto* State=PC->GetPlayerState<APlayerState>();
    return State&&State->GetUniqueId().IsValid()&&AuthorizedDeveloperIds.Contains(State->GetUniqueId().ToString());
#else
    return false;
#endif
}
bool ADayNightCycleManager::RequestDebugAcceleration(APlayerController* PC,bool bHeld)
{
    if(!HasAuthority()||!PC)return false;
    if(!bHeld){DebugRequesters.Remove(PC);UpdateRate();return true;}
    if(!IsDebugAuthorized(PC)||!PC->GetPawn())return false;
    DebugRequesters.Add(PC,PC->GetPawn());UpdateRate();return true;
}
void ADayNightCycleManager::UpdateRate()
{
    for(auto It=DebugRequesters.CreateIterator();It;++It)
        if(!It.Key().IsValid()||!IsDebugAuthorized(It.Key().Get())||It.Key()->GetPawn()!=It.Value().Get())It.RemoveCurrent();
    const float Rate=FMath::Clamp(Configuration.BaseTimeScale,0.f,100.f)*(DebugRequesters.IsEmpty()?1.f:FMath::Clamp(DebugAccelerationMultiplier,1.f,100.f));
    if(FMath::IsNearlyEqual(Rate,Clock.Rate))return;
    const double Now=ServerSeconds();
    Clock.ElapsedAtAnchor=GetElapsedCycleTime();Clock.ServerSecondsAtAnchor=Now;Clock.Rate=Rate;ForceNetUpdate();
}
void ADayNightCycleManager::SetBaseTimeScale(float Scale)
{
    if(!HasAuthority()||!FMath::IsFinite(Scale))return;
    Configuration.BaseTimeScale=FMath::Clamp(Scale,0.f,100.f);UpdateRate();
}
void ADayNightCycleManager::DrawDebugInfo()
{
#if !UE_BUILD_SHIPPING
    if(!GEngine||GetNetMode()==NM_DedicatedServer)return;
    const uint64 Key=uint64(GetUniqueID())+0xD0000000;
    if(!bShowDebugOverlay||!ShowDayNightDebug.GetValueOnGameThread()){GEngine->RemoveOnScreenDebugMessage(Key);return;}
    const auto T=GetCurrentTime();
    const FString Phase=UEnum::GetValueAsString(T.Phase).Replace(TEXT("EDayNightPhase::"),TEXT(""));
    const int32 Seconds=FMath::FloorToInt(T.CycleSeconds);
    GEngine->AddOnScreenDebugMessage(Key,.3f,FColor(224,211,167),FString::Printf(TEXT("Day %lld | %02d:%02d / %.0fs | %s | x%.0f  [hold L: dev/host]"),T.Day,Seconds/60,Seconds%60,Duration(Configuration),*Phase,Clock.Rate),false);
#endif
}
void ADayNightCycleManager::Tick(float Dt)
{
    Super::Tick(Dt);
    if(HasAuthority())
    {
        if(!Baseline.bReady){if(EnvironmentAvailable())CaptureBaseline();else return;}
        UpdateRate();const double Now=GetElapsedCycleTime();DispatchEvents(LastEventElapsed,Now);LastEventElapsed=Now;
        if(ServerSeconds()-LastAnchorRefresh>=5.)
        {
            Clock.ElapsedAtAnchor=Now;Clock.ServerSecondsAtAnchor=ServerSeconds();LastAnchorRefresh=Clock.ServerSecondsAtAnchor;ForceNetUpdate();
        }
    }
    if(!bFirstSyncNotified)OnRep_State();
    if(!HasAuthority()&&Clock.bInitialized&&bPresentationInitialized)
    {
        PresentedElapsed+=Dt*Clock.Rate;
        PresentedElapsed+=(GetElapsedCycleTime()-PresentedElapsed)*(1.-FMath::Exp(-double(Dt)/.35));
    }
    SinceLightingUpdate+=Dt;SinceDebugUpdate+=Dt;
    if(SinceLightingUpdate>=FMath::Max(.016f,Configuration.LightingUpdateInterval)){SinceLightingUpdate=0.f;ApplyLighting();}
    if(SinceDebugUpdate>=.1f){SinceDebugUpdate=0.f;DrawDebugInfo();}
}
void ADayNightCycleManager::EndPlay(const EEndPlayReason::Type Reason)
{
    if(bAppliedLighting&&EnvironmentAvailable())
    {
        Sun->SetActorRotation(Baseline.SunRotation);Sun->GetLightComponent()->SetIntensity(Baseline.SunIntensity);
        for(int32 I=0;I<ExteriorFillLights.Num()&&I<Baseline.FillIntensities.Num();++I)ExteriorFillLights[I]->GetLightComponent()->SetIntensity(Baseline.FillIntensities[I]);
        SkyLight->GetLightComponent()->SetIntensity(Baseline.SkyIntensity);SkyAtmosphere->GetComponent()->SetSkyLuminanceFactor(Baseline.SkyLuminance);
        HeightFog->GetComponent()->SetFogDensity(Baseline.FogDensity);HeightFog->GetComponent()->SetVolumetricFogExtinctionScale(Baseline.FogExtinction);
        auto& PP=PostProcess->Settings;PP.SceneColorTint=Baseline.SceneTint;PP.AutoExposureBias=Baseline.ExposureBias;PP.bOverride_SceneColorTint=Baseline.bOverrideSceneTint;PP.bOverride_AutoExposureBias=Baseline.bOverrideExposureBias;
    }
#if !UE_BUILD_SHIPPING
    if(GEngine)GEngine->RemoveOnScreenDebugMessage(uint64(GetUniqueID())+0xD0000000);
#endif
    Super::EndPlay(Reason);
}
void ADayNightCycleManager::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(ADayNightCycleManager,Configuration);DOREPLIFETIME(ADayNightCycleManager,Clock);DOREPLIFETIME(ADayNightCycleManager,Baseline);
}
