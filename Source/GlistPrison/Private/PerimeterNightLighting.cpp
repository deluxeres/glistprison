#include "PerimeterNightLighting.h"
#include "DayNightCycleManager.h"
#include "Engine/StaticMeshActor.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Materials/MaterialInstanceDynamic.h"

APerimeterNightLighting::APerimeterNightLighting()
{
    PrimaryActorTick.bCanEverTick=true;
    PrimaryActorTick.TickInterval=.05f;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("LightingRoot")));
}
void APerimeterNightLighting::BeginPlay()
{
    Super::BeginPlay();
    if(GetNetMode()==NM_DedicatedServer){SetActorTickEnabled(false);return;}
    if(auto* Cycle=CycleManager.Get())AddTickPrerequisiteActor(Cycle);
    TSet<AStaticMeshActor*> Seen;
    for(const auto& Reference:Fixtures)
    {
        auto* Fixture=Reference.Get();
        if(!Fixture||Seen.Contains(Fixture))continue;
        Seen.Add(Fixture);
        auto* Mesh=Fixture->GetStaticMeshComponent();
        if(!Mesh||!LensMaterial)continue;
        auto* Lens=UMaterialInstanceDynamic::Create(LensMaterial,this);
        Lens->SetScalarParameterValue(TEXT("NightEmission"),0.f);
        OriginalMaterials.Add(Mesh->GetMaterial(0));Meshes.Add(Mesh);LensInstances.Add(Lens);
        Mesh->SetMaterial(0,Lens);
        auto* Light=NewObject<USpotLightComponent>(this);
        AddInstanceComponent(Light);
        Light->SetMobility(EComponentMobility::Movable);
        Light->SetupAttachment(Mesh);
        Light->SetAbsolute(false,false,true); // radius and source size stay in real world centimetres
        Light->SetRelativeLocation(LightLocalPosition);
        Light->SetRelativeRotation(FRotator(-90.,0.,0.));
        Light->IntensityUnits=ELightUnits::Lumens;
        Light->SetIntensity(0.f);Light->SetVisibility(false);
        Light->SetUseTemperature(true);Light->SetTemperature(TemperatureKelvin);
        Light->SetAttenuationRadius(AttenuationRadius);
        Light->SetInnerConeAngle(28.f);Light->SetOuterConeAngle(OuterConeDegrees);
        Light->SetSourceRadius(12.f);Light->SetSoftSourceRadius(8.f);
        Light->SetCastShadows(bCastShadows);
        Light->SetVolumetricScatteringIntensity(.08f);
        Light->bCastVolumetricShadow=false;
        Light->MaxDrawDistance=LightDrawDistance;Light->MaxDistanceFadeRange=1000.f;
        Light->RegisterComponent();Lights.Add(Light);
    }
    Refresh();
    UE_LOG(LogTemp,Display,TEXT("GLIST_PERIMETER_READY fixtures=%d lights=%d shadows=%d"),Fixtures.Num(),Lights.Num(),bCastShadows);
}
void APerimeterNightLighting::Refresh()
{
    const auto* Cycle=CycleManager.Get();
    // Fail dark until the existing clock is available. The map is authored with all lamps off.
    const float Weight=Cycle?Cycle->GetCurrentTime().NightWeight:0.f;
    const float Alpha=FMath::SmoothStep(SwitchOnNightWeight,FMath::Max(SwitchOnNightWeight+.001f,FullBrightnessNightWeight),Weight);
    if(FMath::IsNearlyEqual(Alpha,AppliedAlpha,.0001f))return;
    AppliedAlpha=Alpha;
    for(const auto& Light:Lights)if(IsValid(Light)){Light->SetIntensity(NightLumens*Alpha);Light->SetVisibility(Alpha>.001f);}
    for(const auto& Lens:LensInstances)if(IsValid(Lens))Lens->SetScalarParameterValue(TEXT("NightEmission"),LensEmission*Alpha);
}
void APerimeterNightLighting::Tick(float DeltaSeconds){Super::Tick(DeltaSeconds);Refresh();}
int32 APerimeterNightLighting::GetActiveLampCount() const
{
    int32 Count=0;for(const auto& Light:Lights)if(IsValid(Light)&&Light->IsVisible()&&Light->Intensity>0.f)++Count;
    return Count;
}
void APerimeterNightLighting::EndPlay(const EEndPlayReason::Type Reason)
{
    for(int32 I=0;I<Meshes.Num();++I)if(IsValid(Meshes[I])&&Meshes[I]->GetMaterial(0)==LensInstances[I])Meshes[I]->SetMaterial(0,OriginalMaterials[I]);
    Super::EndPlay(Reason);
}
