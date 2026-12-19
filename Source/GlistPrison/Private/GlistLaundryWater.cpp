#include "GlistLaundryWater.h"
#include "Components/DecalComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "UObject/ConstructorHelpers.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
float Smooth(float A,float B,float X){const float T=FMath::Clamp((X-A)/(B-A),0.f,1.f);return T*T*(3-2*T);}
// Varied pools and run-off, relative to the actor. Shape data is shared with both material MIDs.
const FVector4 Pools[]={
    FVector4(-351,-420,85,78),FVector4(-446,210,155,105),FVector4(-166,490,108,96),
    FVector4(314,-50,185,48),FVector4(219,390,135,90),FVector4(-91,-290,120,92),
    FVector4(449,-450,155,46),FVector4(-231,50,145,98),FVector4(234,-610,175,27)};
// Rotation, edge variation, optical depth, standing-water amount (lower amounts are only damp stains).
const FVector4 PoolStyles[]={
    FVector4(15,.035,.40,1),FVector4(-20,.18,1.35,1),FVector4(25,.07,.65,1),
    FVector4(72,.14,.45,.9),FVector4(-12,.16,1.05,1),FVector4(12,.11,.80,1),
    FVector4(-28,.17,.15,.35),FVector4(30,.15,1.15,1),FVector4(-5,.2,.12,.45)};
float GroundNoise(float X,float Y)
{
    auto Hash=[](int32 X0,int32 Y0)
    {
        uint32 H=uint32(X0)*0x8da6b343u^uint32(Y0)*0xd8163841u;H^=H>>13;H*=0x85ebca6bu;H^=H>>16;
        return float(H&65535u)/65535.f;
    };
    const int32 IX=FMath::FloorToInt(X),IY=FMath::FloorToInt(Y);
    const float U=Smooth(0,1,X-IX),V=Smooth(0,1,Y-IY);
    return FMath::Lerp(FMath::Lerp(Hash(IX,IY),Hash(IX+1,IY),U),FMath::Lerp(Hash(IX,IY+1),Hash(IX+1,IY+1),U),V)*2-1;
}
float Shore(const FVector& P)
{
    float Wet=0;
    for(int32 I=0;I<UE_ARRAY_COUNT(Pools);++I)
    {
        const auto& Pool=Pools[I];const auto& Style=PoolStyles[I];
        const float Angle=FMath::DegreesToRadians(Style.X),C=FMath::Cos(Angle),S=FMath::Sin(Angle);
        const FVector2D R(P.X-Pool.X,P.Y-Pool.Y);
        const FVector2D Q((C*R.X+S*R.Y)/Pool.Z,(-S*R.X+C*R.Y)/Pool.W);
        if(Q.Size()>1.8)continue;
        float Distance=(1-Q.Size())*FMath::Min(Pool.Z,Pool.W);
        if(I==1||I==4||I==7)
        {
            const FVector2D Lobe((Q.X-.58)*1.6,(Q.Y+.24)*1.45);
            const float Other=(1-Lobe.Size())*FMath::Min(Pool.Z,Pool.W)/1.6f;
            const float H=FMath::Max(12.f-FMath::Abs(Distance-Other),0.f)/12.f;
            Distance=FMath::Max(Distance,Other)+H*H*3.f;
        }
        Distance+=Style.Y*FMath::Min(Pool.Z,Pool.W)*(.75f*GroundNoise(P.X/70.f+I*2.3f,P.Y/70.f)+.25f*GroundNoise(P.X/19.f,P.Y/19.f+I));
        Wet=FMath::Max(Wet,Smooth(-3,4,Distance)*float(Style.W));
    }
    return Wet;
}
}

AGlistLaundryWater::AGlistLaundryWater()
{
    PrimaryActorTick.bCanEverTick=true;
    RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    Water=CreateDefaultSubobject<UDecalComponent>(TEXT("WetFloor"));Water->SetupAttachment(RootComponent);
    Water->SetRelativeRotation(FRotator(-90,0,0));Water->DecalSize=FVector(2,730,650);
    Water->FadeScreenSize=.0001f;Water->SortOrder=1;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Wet(TEXT("/Game/Prison/Materials/LaundryWater/M_Laundry_WetFloor_Organic"));
    if(Wet.Succeeded())Water->SetDecalMaterial(Wet.Object);
    Puddle=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ShallowPuddleSurface"));Puddle->SetupAttachment(RootComponent);
    Puddle->SetCollisionEnabled(ECollisionEnabled::NoCollision);Puddle->SetGenerateOverlapEvents(false);
    Puddle->SetCastShadow(false);Puddle->SetCanEverAffectNavigation(false);Puddle->bReceivesDecals=false;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Pool(TEXT("/Game/Prison/Materials/LaundryWater/M_Laundry_ShallowWater_Organic"));
    if(Plane.Succeeded())Puddle->SetStaticMesh(Plane.Object);
    if(Pool.Succeeded())Puddle->SetMaterial(0,Pool.Object);
    Droplets=CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("SmallSplashes"));Droplets->SetupAttachment(RootComponent);
    Droplets->SetCollisionEnabled(ECollisionEnabled::NoCollision);Droplets->SetGenerateOverlapEvents(false);
    Droplets->SetCastShadow(false);Droplets->SetCanEverAffectNavigation(false);
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> DropMaterial(TEXT("/Game/Prison/Materials/LaundryWater/M_Laundry_Droplet"));
    if(Sphere.Succeeded())Droplets->SetStaticMesh(Sphere.Object);
    if(DropMaterial.Succeeded())Droplets->SetMaterial(0,DropMaterial.Object);
}

void AGlistLaundryWater::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);
    Water->DecalSize=FVector(2,HalfExtent.Y,HalfExtent.X);
    // A placed decal's transient MID is not serialized; rebuild from the authored material after loading.
    auto* Base=GetClass()->GetDefaultObject<AGlistLaundryWater>()->Water->GetDecalMaterial();
    Surface=Base?UMaterialInstanceDynamic::Create(Base,this):nullptr;
    Water->SetDecalMaterial(Surface);
    Puddle->SetRelativeLocation(FVector(0,0,.45f));
    Puddle->SetRelativeScale3D(FVector(HalfExtent.X/50.f,HalfExtent.Y/50.f,1));
    auto* PoolBase=GetClass()->GetDefaultObject<AGlistLaundryWater>()->Puddle->GetMaterial(0);
    PuddleSurface=PoolBase?UMaterialInstanceDynamic::Create(PoolBase,this):nullptr;
    Puddle->SetMaterial(0,PuddleSurface);
    for(auto* Material:{Surface.Get(),PuddleSurface.Get()})if(Material)
    {
        const auto P=GetActorLocation();
        Material->SetVectorParameterValue(TEXT("WaterCenter"),FLinearColor(P.X,P.Y,P.Z,0));
        Material->SetVectorParameterValue(TEXT("WaterExtent"),FLinearColor(HalfExtent.X,HalfExtent.Y,0,0));
        for(int32 I=0;I<UE_ARRAY_COUNT(Pools);++I)
        {
            const auto& Pool=Pools[I];
            Material->SetVectorParameterValue(FName(*FString::Printf(TEXT("Pool%d"),I)),FLinearColor(Pool.X,Pool.Y,Pool.Z,Pool.W));
            const auto& Style=PoolStyles[I];
            Material->SetVectorParameterValue(FName(*FString::Printf(TEXT("PoolStyle%d"),I)),FLinearColor(Style.X,Style.Y,Style.Z,Style.W));
        }
    }
}
void AGlistLaundryWater::BeginPlay()
{
    Super::BeginPlay();
    if(GetNetMode()==NM_DedicatedServer){SetActorTickEnabled(false);return;}
    if(!Surface)OnConstruction(GetActorTransform());
    Drops.SetNum(48);
    for(int32 I=0;I<Drops.Num();++I)Droplets->AddInstance(FTransform(FQuat::Identity,FVector::ZeroVector,FVector::ZeroVector));
    SetActorTickEnabled(false);
}
void AGlistLaundryWater::PostRegisterAllComponents()
{
    Super::PostRegisterAllComponents();
    if(!IsTemplate()&&Water)OnConstruction(GetActorTransform());
}
float AGlistLaundryWater::WetnessAt(const FVector& P) const
{
    const FVector Local=P-GetActorLocation();
    if(FMath::Abs(Local.Z)>.6f)return 0;
    const float Edge=FMath::Min(HalfExtent.X-FMath::Abs(Local.X),HalfExtent.Y-FMath::Abs(Local.Y));
    return Smooth(5,35,Edge)*Shore(Local);
}
bool AGlistLaundryWater::AddFootstep(const FVector& P,bool bRunning)
{
    if(!Surface||Drops.IsEmpty()||WetnessAt(P)<.65f||GetNetMode()==NM_DedicatedServer)return false;
    const float Now=GetWorld()->GetTimeSeconds();
    for(auto* Material:{Surface.Get(),PuddleSurface.Get()})if(Material)
        Material->SetVectorParameterValue(FName(*FString::Printf(TEXT("Step%d"),NextRipple)),FLinearColor(P.X,P.Y,Now,bRunning?1.f:.45f));
    NextRipple=(NextRipple+1)%8;
    if(bRunning)
    {
        for(int32 I=0;I<6;++I)
        {
            auto& Drop=Drops[NextDrop];NextDrop=(NextDrop+1)%Drops.Num();
            const float Angle=I*UE_TWO_PI/6+FMath::FRandRange(-.2f,.2f);
            Drop.Origin=P+FVector(0,0,.8f);Drop.Born=Now;
            Drop.Velocity=FVector(FMath::Cos(Angle)*FMath::FRandRange(22.f,48.f),FMath::Sin(Angle)*FMath::FRandRange(22.f,48.f),FMath::FRandRange(48.f,85.f));
        }
        SetActorTickEnabled(true);
    }
    if(FParse::Param(FCommandLine::Get(),TEXT("GlistLaundryWaterTest")))
        UE_LOG(LogTemp,Display,TEXT("GLIST_WATER_STEP running=%d drops=%d x=%.1f y=%.1f"),bRunning,bRunning?6:0,P.X,P.Y);
    return true;
}
void AGlistLaundryWater::Tick(float Dt)
{
    Super::Tick(Dt);bool Active=false;
    const float Now=GetWorld()->GetTimeSeconds();
    for(int32 I=0;I<Drops.Num();++I)
    {
        const auto& Drop=Drops[I];const float Age=Now-Drop.Born;
        FTransform Transform(FQuat::Identity,FVector::ZeroVector,FVector::ZeroVector);
        if(Age>=0&&Age<.38f)
        {
            const FVector P=Drop.Origin+Drop.Velocity*Age-FVector(0,0,200*Age*Age);
            if(P.Z>GetActorLocation().Z+.2f)
            {
                Active=true;const float Fade=1-Smooth(.20f,.38f,Age);
                Transform=FTransform((Drop.Velocity-FVector(0,0,400*Age)).ToOrientationQuat(),P,FVector(.014f,.007f,.007f)*Fade);
            }
        }
        Droplets->UpdateInstanceTransform(I,Transform,true,false,true);
    }
    Droplets->MarkRenderStateDirty();SetActorTickEnabled(Active);
}
void AGlistLaundryWater::ReactToFootstep(ACharacter* Character,bool bRunning,int32 Foot)
{
    for(TActorIterator<AGlistLaundryWater> It(Character->GetWorld());It;++It)
    {
        const FVector Center=It->GetActorLocation(),P=Character->GetActorLocation();
        if(FMath::Abs(P.X-Center.X)>It->HalfExtent.X||FMath::Abs(P.Y-Center.Y)>It->HalfExtent.Y)continue;
        const FName Bone=Foot==1?TEXT("mixamorig_RightFoot"):TEXT("mixamorig_LeftFoot");
        FVector Sole=Character->GetMesh()->DoesSocketExist(Bone)?Character->GetMesh()->GetSocketLocation(Bone):P;
        FHitResult Hit;FCollisionQueryParams Query(SCENE_QUERY_STAT(LaundryFootWater),false,Character);
        if(Character->GetWorld()->LineTraceSingleByChannel(Hit,Sole+FVector(0,0,25),Sole-FVector(0,0,130),ECC_Visibility,Query)&&Hit.ImpactNormal.Z>.9f)
            It->AddFootstep(Hit.ImpactPoint,bRunning);
    }
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Materials/Material.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGlistLaundryWaterTest,"Glist.Water.FootContact",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FGlistLaundryWaterTest::RunTest(const FString&)
{
    auto* World=UWorld::CreateWorld(EWorldType::Game,false);
    auto* Water=World->SpawnActor<AGlistLaundryWater>(FVector(-734,1450,0),FRotator::ZeroRotator);
    Water->DispatchBeginPlay();
    auto* Pool=Cast<UMaterialInstanceDynamic>(Water->Puddle->GetMaterial(0));
    TestTrue(TEXT("The puddle uses the native water shading model"),Pool&&Pool->GetMaterial()->GetShadingModels().HasShadingModel(MSM_SingleLayerWater));
    TestTrue(TEXT("Water sits above the concrete without z-fighting"),FMath::IsNearlyEqual(Water->Puddle->GetRelativeLocation().Z,.45,.0001));
    TestEqual(TEXT("Thin water cannot block or lift the player"),Water->Puddle->GetCollisionEnabled(),ECollisionEnabled::NoCollision);
    FVector Wet,Dry;int32 WetSamples=0,DrySamples=0;
    for(int X=-1300;X<-150;X+=25)for(int Y=800;Y<2100;Y+=25)
    {
        const FVector P(X,Y,0);const float Value=Water->WetnessAt(P);
        if(Value>.95f){Wet=P;++WetSamples;}else if(Value<.01f){Dry=P;++DrySamples;}
    }
    TestTrue(TEXT("Irregular wet and dry areas coexist"),WetSamples>100&&DrySamples>100);
    TestFalse(TEXT("Dry floor has no ripple or splash"),Water->AddFootstep(Dry,true));
    TestFalse(TEXT("Neighbouring room stays dry"),Water->AddFootstep(FVector(-734,500,0),true));
    TestFalse(TEXT("Furniture above the floor stays dry"),Water->AddFootstep(Wet+FVector(0,0,45),true));
    TestTrue(TEXT("Walking creates a ripple"),Water->AddFootstep(Wet,false));
    if(Pool)
    {
        const auto Ripple=Pool->K2_GetVectorParameterValue(TEXT("Step0"));
        TestTrue(TEXT("Foot-contact ripples reach the visible water surface"),FMath::IsNearlyEqual(Ripple.R,float(Wet.X),.01f)&&FMath::IsNearlyEqual(Ripple.G,float(Wet.Y),.01f)&&FMath::IsNearlyEqual(Ripple.A,.45f));
    }
    Water->Tick(0);
    FTransform T;Water->Droplets->GetInstanceTransform(0,T,true);
    TestTrue(TEXT("Walking does not spray droplets"),T.GetScale3D().IsNearlyZero());
    TestTrue(TEXT("Running creates a splash"),Water->AddFootstep(Wet,true));
    Water->Tick(0);int32 Visible=0;
    for(int I=0;I<Water->Droplets->GetInstanceCount();++I){Water->Droplets->GetInstanceTransform(I,T,true);Visible+=!T.GetScale3D().IsNearlyZero();}
    TestEqual(TEXT("Six small droplets per running contact"),Visible,6);
    for(int I=0;I<100;++I)Water->AddFootstep(Wet,true);
    TestEqual(TEXT("Repeated steps retain a bounded pool"),Water->Droplets->GetInstanceCount(),48);
    World->DestroyWorld(false);return true;
}
#endif
