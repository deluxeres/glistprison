#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DayNightCycleManager.generated.h"
class ADirectionalLight;
class ASkyLight;
class ASkyAtmosphere;
class AExponentialHeightFog;
class APostProcessVolume;
class APlayerController;
class APawn;

UENUM(BlueprintType)
enum class EDayNightPhase : uint8 { Morning, Day, Evening, Night };

USTRUCT(BlueprintType)
struct FDayNightConfiguration
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Clock",meta=(ClampMin="1")) double DayDurationSeconds=1200.;
    // Relative phase lengths: at the default day length these are real minutes.
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Schedule",meta=(ClampMin=".01")) float MorningMinutes=1.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Schedule",meta=(ClampMin=".01")) float DayMinutes=14.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Schedule",meta=(ClampMin=".01")) float EveningMinutes=2.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Schedule",meta=(ClampMin=".01")) float NightMinutes=2.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Schedule",meta=(ClampMin=".01")) float DawnMinutes=1.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Clock",meta=(ClampMin="0",ClampMax="100")) float BaseTimeScale=1.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Sun") float SunYawExcursionDegrees=8.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Sun") float SunPitchExcursionDegrees=3.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Night",meta=(ClampMin="0",ClampMax="1")) float NightSunMultiplier=.002f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Night",meta=(ClampMin="0",ClampMax="1")) float NightFillMultiplier=.025f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Night",meta=(ClampMin="0",ClampMax="1")) float NightSkyLightMultiplier=.16f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Night",meta=(ClampMin="0",ClampMax="1")) float NightSkyLuminanceMultiplier=.06f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Night",meta=(ClampMin="1",ClampMax="10")) float NightFogMultiplier=2.5f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Night",meta=(ClampMin="0",ClampMax=".05")) float NightFogAddition=.001f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Night",meta=(ClampMin="1",ClampMax="10")) float NightVolumetricExtinctionMultiplier=1.5f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Night") FLinearColor NightSceneTint=FLinearColor(.85f,.91f,1.f);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Night") float NightExposureBiasOffset=0.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Performance",meta=(ClampMin=".016",ClampMax=".2")) float LightingUpdateInterval=.025f;
};

USTRUCT(BlueprintType)
struct FDayNightEvaluation
{
    GENERATED_BODY()
    UPROPERTY(BlueprintReadOnly) int64 Day=1;
    UPROPERTY(BlueprintReadOnly) double CycleSeconds=0.;
    UPROPERTY(BlueprintReadOnly) float NormalizedTime=0.f;
    UPROPERTY(BlueprintReadOnly) EDayNightPhase Phase=EDayNightPhase::Morning;
    UPROPERTY(BlueprintReadOnly) float NightWeight=0.f;
};

USTRUCT()
struct FDayNightClockSnapshot
{
    GENERATED_BODY()
    UPROPERTY() double ElapsedAtAnchor=0.;
    UPROPERTY() double ServerSecondsAtAnchor=0.;
    UPROPERTY() float Rate=1.f;
    UPROPERTY() bool bInitialized=false;
};

USTRUCT()
struct FDayNightLightingBaseline
{
    GENERATED_BODY()
    UPROPERTY() FRotator SunRotation=FRotator::ZeroRotator;
    UPROPERTY() float SunIntensity=0.f;
    UPROPERTY() TArray<float> FillIntensities;
    UPROPERTY() float SkyIntensity=0.f;
    UPROPERTY() FLinearColor SkyLuminance=FLinearColor::White;
    UPROPERTY() float FogDensity=0.f;
    UPROPERTY() float FogExtinction=1.f;
    UPROPERTY() FLinearColor SceneTint=FLinearColor::White;
    UPROPERTY() float ExposureBias=0.f;
    UPROPERTY() bool bOverrideSceneTint=false;
    UPROPERTY() bool bOverrideExposureBias=false;
    UPROPERTY() bool bReady=false;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FDayNightPhaseChanged,EDayNightPhase,PreviousPhase,EDayNightPhase,NewPhase,int64,DayNumber);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FDayNightDayStarted,int64,DayNumber);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FDayNightSynchronized);

/** Server-authoritative clock. Changes only existing environment actors during play. */
UCLASS(Blueprintable)
class GLISTPRISON_API ADayNightCycleManager : public AActor
{
    GENERATED_BODY()
public:
    ADayNightCycleManager();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Replicated,Category="Day Night") FDayNightConfiguration Configuration;
    UPROPERTY(EditInstanceOnly,BlueprintReadOnly,Category="Environment") TSoftObjectPtr<ADirectionalLight> Sun;
    UPROPERTY(EditInstanceOnly,BlueprintReadOnly,Category="Environment") TArray<TSoftObjectPtr<ADirectionalLight>> ExteriorFillLights;
    UPROPERTY(EditInstanceOnly,BlueprintReadOnly,Category="Environment") TSoftObjectPtr<ASkyLight> SkyLight;
    UPROPERTY(EditInstanceOnly,BlueprintReadOnly,Category="Environment") TSoftObjectPtr<ASkyAtmosphere> SkyAtmosphere;
    UPROPERTY(EditInstanceOnly,BlueprintReadOnly,Category="Environment") TSoftObjectPtr<AExponentialHeightFog> HeightFog;
    UPROPERTY(EditInstanceOnly,BlueprintReadOnly,Category="Environment") TSoftObjectPtr<APostProcessVolume> PostProcess;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Debug") bool bEnableDebugAcceleration=true;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Debug") bool bShowDebugOverlay=true;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Debug",meta=(ClampMin="1",ClampMax="100")) float DebugAccelerationMultiplier=60.f;
    // Server configuration only. Matches authenticated PlayerState UniqueNetId, never a client-supplied name.
    UPROPERTY(EditAnywhere,Category="Debug") TArray<FString> AuthorizedDeveloperIds;
    // Gameplay delegates are emitted on authority only; late joiners do not replay past events.
    UPROPERTY(BlueprintAssignable,Category="Events") FDayNightPhaseChanged OnPhaseChanged;
    UPROPERTY(BlueprintAssignable,Category="Events") FDayNightDayStarted OnDayStarted;
    UPROPERTY(BlueprintAssignable,Category="Events") FDayNightSynchronized OnTimeSynchronized;
    UFUNCTION(BlueprintPure,Category="Day Night") FDayNightEvaluation GetCurrentTime() const;
    UFUNCTION(BlueprintPure,Category="Day Night") double GetElapsedCycleTime() const;
    UFUNCTION(BlueprintPure,Category="Day Night") float GetEffectiveTimeScale() const { return Clock.Rate; }
    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="Day Night") void SetBaseTimeScale(float Scale);
    bool RequestDebugAcceleration(APlayerController* Requester,bool bHeld);
    bool IsDebugAuthorized(const APlayerController* Requester) const;
    static FDayNightEvaluation EvaluateTime(double Elapsed,const FDayNightConfiguration& Config);
    static TArray<double> PhaseBoundaries(const FDayNightConfiguration& Config);
private:
    friend class ADayNightCycleTestProbe;
    UPROPERTY(ReplicatedUsing=OnRep_State) FDayNightClockSnapshot Clock;
    UPROPERTY(ReplicatedUsing=OnRep_State) FDayNightLightingBaseline Baseline;
    UFUNCTION() void OnRep_State();
    double ServerSeconds() const;
    bool EnvironmentAvailable() const;
    void CaptureBaseline();
    void ApplyLighting();
    void DispatchEvents(double Previous,double Current);
    void UpdateRate();
    void DrawDebugInfo();
    TMap<TWeakObjectPtr<APlayerController>,TWeakObjectPtr<APawn>> DebugRequesters;
    double LastEventElapsed=0.,LastAnchorRefresh=0.;
    float SinceLightingUpdate=0.f,SinceDebugUpdate=0.f;
    bool bFirstSyncNotified=false,bAppliedLighting=false;
    double PresentedElapsed=0.;
    bool bPresentationInitialized=false;
};
