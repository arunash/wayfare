import Photos
import AppKit
setvbuf(stdout,nil,_IOLBF,0)
let args=CommandLine.arguments
let ids=try! String(contentsOfFile: args[1]).split(separator:"\n").map{String($0)+"/L0/001"}
let outDir=args[2]
let res=PHAsset.fetchAssets(withLocalIdentifiers: ids, options: nil)
print("found", res.count, "of", ids.count)
let sem=DispatchSemaphore(value:0)
let q=DispatchQueue(label:"w")
Thread.detachNewThread {
res.enumerateObjects { a,_,_ in
  let u=String(a.localIdentifier.prefix(36))
  if a.mediaType == .video {
    let path="\(outDir)/\(u).mov"
    if FileManager.default.fileExists(atPath: path) { return }
    guard let r=PHAssetResource.assetResources(for:a).first(where:{$0.type == .video}) else { print("novid",u); return }
    let o=PHAssetResourceRequestOptions(); o.isNetworkAccessAllowed=true
    PHAssetResourceManager.default().writeData(for:r, toFile: URL(fileURLWithPath:path), options:o){ e in print(e == nil ? "ok":"err", u, e?.localizedDescription ?? ""); sem.signal() }
    sem.wait(); return
  }
  let path="\(outDir)/\(u).jpg"
  if FileManager.default.fileExists(atPath: path) { return }
  let o=PHImageRequestOptions(); o.isNetworkAccessAllowed=true; o.deliveryMode = .highQualityFormat; o.isSynchronous=false; o.resizeMode = .exact
  PHImageManager.default().requestImage(for:a, targetSize: CGSize(width:2000,height:2000), contentMode:.aspectFit, options:o){ img, info in
    if let img=img, let t=img.tiffRepresentation, let b=NSBitmapImageRep(data:t), let j=b.representation(using:.jpeg, properties:[.compressionFactor:0.85]) {
      try? j.write(to: URL(fileURLWithPath:path)); print("ok",u,Int(img.size.width),Int(img.size.height))
    } else { print("fail",u, info ?? [:]) }
    sem.signal()
  }
  sem.wait()
}
print("done"); exit(0)
}
RunLoop.main.run()
