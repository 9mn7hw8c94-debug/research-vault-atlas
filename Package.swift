// swift-tools-version: 5.9
import PackageDescription
let package=Package(name:"ResearchVault",
    products:[.library(name:"ResearchVault",targets:["ResearchVault"])],
    targets:[.target(name:"ResearchVault",path:"macos")])
