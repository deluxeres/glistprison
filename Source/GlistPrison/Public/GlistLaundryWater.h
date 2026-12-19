#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlistLaundryWater.generated.h"

class UDecalComponent;
class UInstancedStaticMeshComponent;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class ACharacter;

/** A thin wet floor, with local foot-contact ripples and a bounded pool of small droplets. */
UCLASS()
class GLISTPRISON_API AGlistLaundryWater : public AActor
{
    GENERATED_BODY()
public:
    AGlistLaundryWater();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UDecalComponent> Water;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Puddle;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Droplets;
    UPROPERTY(EditAnywhere, Category="Water") FVector2D HalfExtent=FVector2D(650,730);
    float WetnessAt(const FVector& Position) const;
    bool AddFootstep(const FVector& Position, bool bRunning);
    static void ReactToFootstep(ACharacter* Character, bool bRunning, int32 Foot);
    virtual void OnConstruction(const FTransform& Transform) override;
    virtual void PostRegisterAllComponents() override;
private:
    struct FDrop { FVector Origin,Velocity; float Born=-100.f; };
    TArray<FDrop> Drops;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Surface;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> PuddleSurface;
    int32 NextRipple=0,NextDrop=0;
};
