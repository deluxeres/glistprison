#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlistCellDoorTestProbe.generated.h"
class AGlistCellDoorControl;
class AGlistCharacter;
class APlayerController;
class ACharacter;

/** Only placed on a separate validation map, enabled by -GlistCellDoorTest. */
UCLASS(NotBlueprintable)
class GLISTPRISON_API AGlistCellDoorTestProbe : public AActor
{
    GENERATED_BODY()
public:
    AGlistCellDoorTestProbe();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
private:
    UPROPERTY() TObjectPtr<AGlistCellDoorControl> Control;
    UPROPERTY() TObjectPtr<AGlistCharacter> Character;
    UPROPERTY() TObjectPtr<APlayerController> PC;
    UPROPERTY() TObjectPtr<ACharacter> Blocker;
    TArray<TPair<TWeakObjectPtr<AActor>,FVector>> Parts;
    FVector NearPosition=FVector::ZeroVector;
    float PhaseTime=0.f,TotalTime=0.f;
    int32 Phase=0;
    bool bRelease=false,bGreenOn=false,bGreenOff=false,bRedOn=false,bRedOff=false,bFinished=false;
    void PressE();
    void AimAtPanel();
    void NextPhase();
    void Finish(bool Pass,const TCHAR* Reason);
    bool CheckPositions(float Progress) const;
    void SpawnBlocker();
    void RunNetworkTest(float Dt);
};
