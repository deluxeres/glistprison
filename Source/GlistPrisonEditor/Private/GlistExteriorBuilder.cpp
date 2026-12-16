#include "GlistExteriorBuilder.h"
#include "Editor.h"
#include "Landscape.h"
#include "LandscapeInfo.h"
#include "Materials/MaterialInterface.h"
#include "PCGComponent.h"
#include "PCGGraph.h"
#include "Components/BoxComponent.h"
#include "Engine/StaticMesh.h"
#include "Subsystems/PCGSubsystem.h"
#include "Misc/FileHelper.h"
#include "HAL/PlatformProcess.h"
#include "Async/TaskGraphInterfaces.h"

ALandscape* UGlistExteriorBuilder::CreateTerrain(const FString& HeightFile,UMaterialInterface* Material,FVector Origin,int32 Size,float Spacing)
{
 UWorld* World=GEditor?GEditor->GetEditorWorldContext().World():nullptr;
 TArray<uint8> Bytes;
 if(!World||World->IsGameWorld()||!Material||Size<64||(Size-1)%63||!FFileHelper::LoadFileToArray(Bytes,*HeightFile)||Bytes.Num()!=Size*Size*2)return nullptr;
 TArray<uint16> Heights;Heights.SetNumUninitialized(Size*Size);FMemory::Memcpy(Heights.GetData(),Bytes.GetData(),Bytes.Num());
 auto* L=World->SpawnActor<ALandscape>(Origin,FRotator::ZeroRotator);
 if(!L)return nullptr;
 L->SetActorLabel(TEXT("PrisonExterior | Natural landscape"));L->SetFolderPath(TEXT("PrisonExterior/Terrain"));
 L->SetActorScale3D(FVector(Spacing,Spacing,100));L->LandscapeMaterial=Material;
 TMap<FGuid,TArray<uint16>> HeightData;HeightData.Add(FGuid(),MoveTemp(Heights));
 TMap<FGuid,TArray<FLandscapeImportLayerInfo>> Layers;Layers.Add(FGuid(),{});
 L->Import(FGuid::NewGuid(),0,0,Size-1,Size-1,1,63,HeightData,*HeightFile,Layers,ELandscapeImportAlphamapType::Additive,{});
 L->RegisterAllComponents();L->PostEditChange();L->MarkPackageDirty();
 return L;
}
bool UGlistExteriorBuilder::GenerateForest(UPCGComponent* Component,float TimeoutSeconds)
{
 if(!Component||!GEditor||Component->GetWorld()->IsGameWorld())return false;
 auto* Subsystem=UPCGSubsystem::GetInstance(Component->GetWorld());if(!Subsystem)return false;
 Component->GenerateLocal(true);
 const double End=FPlatformTime::Seconds()+TimeoutSeconds;
 do
 {
  Subsystem->Tick(1.f/30.f);
  FTaskGraphInterface::Get().ProcessThreadUntilIdle(ENamedThreads::GameThread);
  FPlatformProcess::Sleep(.001f);
 }while(Component->IsGenerating()&&FPlatformTime::Seconds()<End);
 Component->GetOwner()->MarkPackageDirty();return !Component->IsGenerating();
}
UPCGComponent* UGlistExteriorBuilder::CreateForestComponent(UPCGGraphInterface* Graph,FVector Center,FVector Extent,const FString& Label)
{
 UWorld* W=GEditor?GEditor->GetEditorWorldContext().World():nullptr;if(!W||W->IsGameWorld()||!Graph)return nullptr;
 auto* A=W->SpawnActor<AActor>();A->SetActorLabel(Label);A->SetFolderPath(TEXT("PrisonExterior/PCG"));
 auto* B=NewObject<UBoxComponent>(A,TEXT("ForestBounds"));A->SetRootComponent(B);A->AddInstanceComponent(B);
 B->SetBoxExtent(Extent);B->SetCollisionEnabled(ECollisionEnabled::NoCollision);B->SetMobility(EComponentMobility::Static);B->RegisterComponent();A->SetActorLocation(Center);
 auto* C=NewObject<UPCGComponent>(A,TEXT("EditorGeneratedForest"));A->AddInstanceComponent(C);C->GenerationTrigger=EPCGComponentGenerationTrigger::GenerateOnDemand;
 C->SetGraph(Graph);C->RegisterComponent();C->SetComponentTickEnabled(false);A->MarkPackageDirty();return C;
}
bool UGlistExteriorBuilder::ConfigureForestMesh(UStaticMesh* Mesh)
{
 if(!Mesh||!Mesh->IsSourceModelValid(0))return false;
 Mesh->Modify();Mesh->SetNumSourceModels(4);Mesh->SetAutoComputeLODScreenSize(false);
 const float Ratio[]={1.f,.35f,.10f,.025f},Screen[]={1.f,.25f,.09f,.025f};
 for(int32 I=0;I<4;++I)
 {
  auto& Source=Mesh->GetSourceModel(I);Source.ReductionSettings.PercentTriangles=Ratio[I];Source.ReductionSettings.BaseLODModel=0;
  Source.ScreenSize=Screen[I];Source.BuildSettings.bGenerateLightmapUVs=false;
 }
 auto Nanite=Mesh->GetNaniteSettings();Nanite.bEnabled=false;Mesh->SetNaniteSettings(Nanite);
 Mesh->Build(false);Mesh->PostEditChange();Mesh->MarkPackageDirty();return Mesh->GetNumLODs()==4;
}
