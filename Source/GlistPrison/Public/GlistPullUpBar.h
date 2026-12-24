#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlistPullUpBar.generated.h"

class AGlistCharacter;

/** Place the actor origin at the middle of the crossbar, with local Y along the bar. */
UCLASS()
class GLISTPRISON_API AGlistPullUpBar : public AActor
{
    GENERATED_BODY()

public:
    AGlistPullUpBar();
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;

    bool CanUse(const AGlistCharacter& Player, const FRotator& View) const;
    bool TryMount(AGlistCharacter& Player, const FRotator& View);
    void Release(AGlistCharacter& Player);
    void SetGrip(const AGlistCharacter& Player, bool bHeld);
    void Press(const AGlistCharacter& Player);
    float GetProgress() const { return Progress; }
    int32 GetRepetitions() const { return Repetitions; }
    virtual FVector GetGripPoint(const AGlistCharacter& Player, bool bRight) const;
    virtual FVector GetUseLocation() const { return GetActorLocation() - FVector(0, 0, 166); }
    virtual FRotator GetMountFacing(const FVector& MountPosition) const;

    UPROPERTY(EditInstanceOnly, Category="Pull Up", meta=(ClampMin="1"))
    float RepetitionSeconds = 3.5f;

    UPROPERTY(EditInstanceOnly, Category="Pull Up", meta=(ClampMin="12"))
    float GripHalfSpan = 27.f;

    UPROPERTY(EditInstanceOnly, Category="Pull Up", meta=(ClampMin="100"))
    float UseRadius = 165.f;

protected:
    virtual bool FindMountPosition(const AGlistCharacter& Player, FVector& Mount) const;
    virtual bool IsReadyToLift() const { return true; }
    virtual void OnOccupantChanged() {}
    bool IsOccupied() const;

private:
    UFUNCTION() void OnRep_Occupant() { OnOccupantChanged(); }

    UPROPERTY(ReplicatedUsing=OnRep_Occupant)
    TObjectPtr<AGlistCharacter> Occupant;

    UPROPERTY(Replicated)
    float Progress = 0.f;

    UPROPERTY(Replicated)
    int32 Repetitions = 0;

    bool bGripHeld = false;
    bool bLowering = false;
    float LastPressTime = -100.f;
};
