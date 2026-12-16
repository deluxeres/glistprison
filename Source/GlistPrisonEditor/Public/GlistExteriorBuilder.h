#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GlistExteriorBuilder.generated.h"
class ALandscape;
class UPCGComponent;
class UPCGGraphInterface;
class UMaterialInterface;
class UStaticMesh;
UCLASS()
class GLISTPRISONEDITOR_API UGlistExteriorBuilder : public UBlueprintFunctionLibrary
{
 GENERATED_BODY()
public:
 UFUNCTION(BlueprintCallable,Category="Glist|Exterior")
 static ALandscape* CreateTerrain(const FString& HeightFile,UMaterialInterface* Material,FVector Origin,int32 Size=505,float Spacing=150.f);
 UFUNCTION(BlueprintCallable,Category="Glist|Exterior")
 static bool GenerateForest(UPCGComponent* Component,float TimeoutSeconds=120.f);
 UFUNCTION(BlueprintCallable,Category="Glist|Exterior")
 static UPCGComponent* CreateForestComponent(UPCGGraphInterface* Graph,FVector Center,FVector Extent,const FString& Label);
 UFUNCTION(BlueprintCallable,Category="Glist|Exterior")
 static bool ConfigureForestMesh(UStaticMesh* Mesh);
};
