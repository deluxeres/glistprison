#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlistCrouchTestProbe.generated.h"
class UCameraComponent;
class AGlistCharacter;
UCLASS(NotBlueprintable)
class GLISTPRISON_API AGlistCrouchTestProbe : public AActor
{
    GENERATED_BODY()
public:
    AGlistCrouchTestProbe();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
private:
    void Finish(bool Pass,const TCHAR* Reason);
    void TestPullUp(float DeltaSeconds, APlayerController& Controller, AGlistCharacter& Player);
    void TestBenchPress(float DeltaSeconds, APlayerController& Controller, AGlistCharacter& Player);
    UPROPERTY() TObjectPtr<UCameraComponent> Camera;
    int32 Phase=0,Directions=0;
    float Timer=0,Total=0,StandingEye=0;
    bool bReady=false,bDone=false,bSpawnChecked=false,bRemoteCrouch=false,bShot=false;
};
