#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlistCodeGateTestProbe.generated.h"
class AGlistCodeGate;class AGlistCharacter;class ACharacter;class APlayerController;
/** Opt-in runtime acceptance probe, never spawned during ordinary play. */
UCLASS(NotBlueprintable,Transient)
class GLISTPRISON_API AGlistCodeGateTestProbe:public AActor
{
 GENERATED_BODY()
public:
 AGlistCodeGateTestProbe();virtual void Tick(float Dt) override;
private:
 UPROPERTY() TObjectPtr<AGlistCodeGate> Gate;
 UPROPERTY() TObjectPtr<AGlistCharacter> User;
 UPROPERTY() TObjectPtr<APlayerController> PC;
 UPROPERTY() TObjectPtr<ACharacter> Blocker;
 int32 Phase=0;float Total=0,Elapsed=0;bool Intermediate=false,Closing=false;
 FTransform InitialFrame;
 void Next(){++Phase;Elapsed=0;}
 void Finish(bool Pass,const TCHAR* Reason);
};
