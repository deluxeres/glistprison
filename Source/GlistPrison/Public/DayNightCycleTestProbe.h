#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DayNightCycleManager.h"
#include "DayNightCycleTestProbe.generated.h"
class AGlistCharacter;
class APlayerController;
class UCameraComponent;
UCLASS()
class GLISTPRISON_API ADayNightCycleTestProbe : public AActor
{
    GENERATED_BODY()
public:
    ADayNightCycleTestProbe();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
private:
    UFUNCTION() void DayStarted(int64 Day);
    UFUNCTION() void PhaseChanged(EDayNightPhase Previous,EDayNightPhase Current,int64 Day);
    void Finish(bool bPass,const TCHAR* Reason);
    void RunClient(float Dt);
    void SetL(bool bHeld);
    void Shot(const TCHAR* Name);
    UPROPERTY() TObjectPtr<ADayNightCycleManager> Manager;
    UPROPERTY() TObjectPtr<AGlistCharacter> Character;
    UPROPERTY() TObjectPtr<APlayerController> PC;
    UPROPERTY() TObjectPtr<UCameraComponent> Camera;
    float Seconds=0.f,PhaseSeconds=0.f;
    double StartElapsed=0.,FastElapsed=0.,FastWorldTime=0.;
    int32 Stage=0,SeenPhases=0,NewDays=0;
    bool bFinished=false,bSawNight=false,bSawSlow=false,bSawFast=false,bL=false,bVisual=false,bClient=false,bServer=false;
};
