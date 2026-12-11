#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlistMirror.generated.h"
class UStaticMeshComponent;
class USceneCaptureComponent2D;
class UTextureRenderTarget2D;
class UMaterialInterface;
class UMaterialInstanceDynamic;

/** PBR mirror surface using the main renderer's reflections, without extra scene renders. */
UCLASS()
class GLISTPRISON_API AGlistMirror : public AActor
{
    GENERATED_BODY()
public:
    AGlistMirror();
    virtual void Tick(float Dt) override;
    virtual bool ShouldTickIfViewportsOnly() const override { return false; }
    virtual void OnConstruction(const FTransform& Transform) override;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Surface;
    UPROPERTY(VisibleAnywhere) TObjectPtr<USceneCaptureComponent2D> Capture;
    UPROPERTY(EditAnywhere, Category="Mirror") FVector2D SurfaceSize = FVector2D(96,112);
    UPROPERTY(EditAnywhere, Category="Mirror") TObjectPtr<UMaterialInterface> MirrorMaterial;
    UPROPERTY(EditAnywhere, Category="Mirror",meta=(ClampMin="128",ClampMax="2048")) int32 Resolution = 1024;
    UPROPERTY(EditAnywhere, Category="Mirror",meta=(ClampMin="1",ClampMax="60")) float RefreshRate = 20;
    UPROPERTY(EditAnywhere, Category="Mirror") float MaxViewDistance = 800;
    UPROPERTY(Transient, BlueprintReadOnly) TObjectPtr<UTextureRenderTarget2D> ReflectionTarget;
    UFUNCTION(BlueprintCallable) void RefreshFromView(FVector ViewLocation);
private:
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> DynamicMaterial;
    float SinceCapture = 100;
    void PrepareSurface();
};
