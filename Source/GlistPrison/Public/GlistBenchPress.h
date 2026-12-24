#pragma once

#include "GlistPullUpBar.h"
#include "GlistBenchPress.generated.h"

class UStaticMeshComponent;

/** Attach to the bench Blueprint that supplies the equipment and pose markers. */
UCLASS()
class GLISTPRISON_API AGlistBenchPress : public AGlistPullUpBar
{
    GENERATED_BODY()

public:
    AGlistBenchPress();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual FVector GetUseLocation() const override;
    virtual FVector GetGripPoint(const AGlistCharacter& Player, bool bRight) const override;
    virtual FRotator GetMountFacing(const FVector& MountPosition) const override;
    FVector GetPadLocation() const;
    FVector GetBarCenter() const;
    FVector GetPressBottom() const;

    UPROPERTY(EditInstanceOnly, Category="Bench Press", meta=(ClampMin="10"))
    float MaxPressTravel = 31.f;

protected:
    virtual bool FindMountPosition(const AGlistCharacter& Player, FVector& Mount) const override;
    virtual bool IsReadyToLift() const override;
    virtual void OnOccupantChanged() override;

private:
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Barbell;
    UPROPERTY(Transient) TObjectPtr<USceneComponent> Rest;
    UPROPERTY(Transient) TObjectPtr<USceneComponent> Top;
    UPROPERTY(Transient) TObjectPtr<USceneComponent> Bottom;
    UPROPERTY(Transient) TObjectPtr<USceneComponent> Pad;
    float Unrack = 0.f;
    float VisibleProgress = 0.f;
};
