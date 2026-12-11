#include "GlistMirror.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "UObject/ConstructorHelpers.h"

AGlistMirror::AGlistMirror()
{
    PrimaryActorTick.bCanEverTick=false;
    bReplicates=false;
    auto* Root=CreateDefaultSubobject<USceneComponent>(TEXT("MirrorRoot"));SetRootComponent(Root);
    Surface=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ReflectionSurface"));Surface->SetupAttachment(Root);
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane"));
    Surface->SetStaticMesh(Plane.Object);Surface->SetRelativeRotation(FRotator(-90,0,0));
    Surface->SetCollisionEnabled(ECollisionEnabled::NoCollision);Surface->SetCastShadow(false);
    Surface->bVisibleInRayTracing=true;
    // Keep the old named subobject for saved-map compatibility; it never captures or ticks.
    Capture=CreateDefaultSubobject<USceneCaptureComponent2D>(TEXT("MirrorCapture"));Capture->SetupAttachment(Root);
    Capture->bCaptureEveryFrame=false;Capture->bCaptureOnMovement=false;
    Capture->bAlwaysPersistRenderingState=false;Capture->bAutoActivate=false;
    Capture->PrimaryComponentTick.bCanEverTick=false;
}
void AGlistMirror::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);
    SetActorTickEnabled(false);
    Surface->SetRelativeRotation(FRotator(-90,0,0));
    Surface->SetRelativeScale3D(FVector(SurfaceSize.Y/100,SurfaceSize.X/100,1));
    Surface->bVisibleInRayTracing=true;
    if(MirrorMaterial)Surface->SetMaterial(0,MirrorMaterial);
    Capture->bCaptureEveryFrame=false;Capture->bCaptureOnMovement=false;
    Capture->bAlwaysPersistRenderingState=false;Capture->TextureTarget=nullptr;
    Capture->Deactivate();Capture->SetComponentTickEnabled(false);
    ReflectionTarget=nullptr;DynamicMaterial=nullptr;
}
// Old saved references remain callable, but allocate no targets and render no extra views.
void AGlistMirror::Tick(float Dt) { Super::Tick(Dt); }
void AGlistMirror::RefreshFromView(FVector ViewLocation) {}
void AGlistMirror::PrepareSurface() {}
