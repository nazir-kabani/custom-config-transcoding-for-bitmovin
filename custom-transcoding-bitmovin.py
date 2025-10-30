import argparse
import requests
import json

parser = argparse.ArgumentParser(
    description="Provide bitmovin variables"
)

parser.add_argument(
    "-n", "--name", metavar="name",
    required=True, help="Add file name."
)

parser.add_argument(
    "-d", "--description", metavar="description",
    required=False, help="provide description."
)

parser.add_argument(
    "-k", "--key", metavar="key",
    required=True, help="Bitmovin API Key."
)

parser.add_argument(
    "-t", "--tenant", metavar="tenant",
    required=True, help="Bitmovin tenant id."
)

parser.add_argument(
    "-i", "--input", metavar="input",
    required=True, help="Bitmovin input id."
)

parser.add_argument(
    "-o", "--output", metavar="output",
    required=True, help="Bitmovin output id."
)

parser.add_argument(
    "-iPath", "--inputPath", metavar="inputPath",
    required=True, help="Input Path."
)

parser.add_argument(
    "-oPath", "--outputPath", metavar="outputPath",
    required=True, help="output Path."
)


parser.add_argument(
    "-vc", "--videoConfig", metavar="videoConfig",
    required=True, help="Video config ID."
)

parser.add_argument(
    "-ac", "--audioConfig", metavar="audioConfig",
    required=True, help="Audio config ID."
)

args = parser.parse_args()
asset_name=args.name
asset_description=args.description
bitmovin_api_key=args.key
bitmovin_tenant_id=args.tenant
input_id=args.input
output_id=args.output
input_path=args.inputPath
output_path=args.outputPath
video_config_id=args.videoConfig
audio_config_id=args.audioConfig


def create_stream(encoding_id, input_id, input_path, codec_config_id, api_key, tenant_id, stream_type):
    """Creates a video or audio stream."""
    url = f"https://api.bitmovin.com/v1/encoding/encodings/{encoding_id}/streams"
    payload = {
        "inputStreams": [
            {
                "inputId": input_id,
                "inputPath": f"/{input_path}",
                "selectionMode": "AUTO"
            }
        ],
        "codecConfigId": codec_config_id,
        "conditions": {
            "type": "CONDITION",
            "attribute": "INPUTSTREAM",
            "operator": "==",
            "value": "TRUE"
        },
        "mode": "STANDARD"
    }
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "X-Api-Key": api_key,
        "X-Tenant-Org-Id": tenant_id
    }
    response = requests.post(url, json=payload, headers=headers)
    if response.status_code != 201:
        print(f"{stream_type.capitalize()} stream creation failed with status code: {response.status_code}")
        print(f"Error response: {response.json()}")
        exit()

    response_data = response.json()
    stream_id = response_data['data']['result']['id']
    print(f"{stream_type.capitalize()} stream ID successfully created!")
    return stream_id


def create_muxing(encoding_id, output_id, output_path, stream_id, muxing_type, api_key, tenant_id):
    """Creates a video or audio muxing."""
    url = f"https://api.bitmovin.com/v1/encoding/encodings/{encoding_id}/muxings/ts"
    payload = {
        "streams": [
            {
                "streamId": stream_id
            }
        ],
        "outputs": [
            {
                "outputId": output_id,
                "outputPath": f"/{output_path}//h264/{muxing_type}/",
                "acl": [
                    {
                        "permission": "PUBLIC_READ"
                    }
                ]
            }
        ],
        "segmentLength": 6,
        "initSegmentName": "init.mp4",
        "segmentNaming": "seg_%number%.ts"
    }
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "X-Api-Key": api_key,
        "X-Tenant-Org-Id": tenant_id
    }
    response = requests.post(url, json=payload, headers=headers)
    if response.status_code != 201:
        print(f"{muxing_type.capitalize()} muxing creation failed with status code: {response.status_code}")
        print(f"Error response: {response.json()}")
        exit()

    response_data = response.json()
    muxing_id = response_data['data']['result']['id']
    print(f"{muxing_type.capitalize()} muxing ID successfully created!")
    return muxing_id


## Create Encoding

create_encoding_url = "https://api.bitmovin.com/v1/encoding/encodings"

create_encoding_payload = {
    "name": asset_name,
    "description": asset_description,
    "customData": "string", 
    "cloudRegion": "AKAMAI_US_SEA",
    "encoderVersion": "BETA",
    "encodingMode": "THREE_PASS"
}

create_encoding_headers = {
    "accept": "application/json",
    "content-type": "application/json",
    "X-Api-Key":bitmovin_api_key,
    "X-Tenant-Org-Id":bitmovin_tenant_id
}

create_encoding_response = requests.post(create_encoding_url, json=create_encoding_payload, headers=create_encoding_headers)

if create_encoding_response.status_code != 201:
    print("Encoding creation failed with status code: ", create_encoding_response.status_code)
    print("Error response: ", create_encoding_response.json())
    exit()

create_encoding_response_json_data=create_encoding_response.json()
encodingId=create_encoding_response_json_data['data']['result']['id']
print('Encoding ID successfully created!!')

## Create video and audio streams
videoStreamId = create_stream(encodingId, input_id, input_path, video_config_id, bitmovin_api_key, bitmovin_tenant_id, "video")
audioStreamId = create_stream(encodingId, input_id, input_path, audio_config_id, bitmovin_api_key, bitmovin_tenant_id, "audio")

## Create video and audio muxings
videoMuxingId = create_muxing(encodingId, output_id, output_path, videoStreamId, "video", bitmovin_api_key, bitmovin_tenant_id)
audioMuxingId = create_muxing(encodingId, output_id, output_path, audioStreamId, "audio", bitmovin_api_key, bitmovin_tenant_id)

## Create hls manifest

create_hls_manifest_url = "https://api.bitmovin.com/v1/encoding/manifests/hls/default"

create_hls_manifest_payload = {
   "name":output_path+"-HLS Manifest",
   "outputs":[
      {
         "outputId":output_id,
         "outputPath":"/"+output_path+"/",
         "acl":[
            {
               "permission":"PUBLIC_READ"
            }
         ]
      }
   ],
   "manifestName":"index.m3u8",
   "encodingId":encodingId
}

create_hls_manifest_headers = {
    "accept": "application/json",
    "content-type": "application/json",
    "X-Api-Key":bitmovin_api_key,
    "X-Tenant-Org-Id":bitmovin_tenant_id
}

create_hls_manifest_response = requests.post(create_hls_manifest_url, json=create_hls_manifest_payload, headers=create_hls_manifest_headers)

if create_hls_manifest_response.status_code != 201:
    print("HLS manifest creation failed with status code: ", create_hls_manifest_response.status_code)
    print("Error response: ", create_hls_manifest_response.json())
    exit()

create_hls_manifest_response_json_data=create_hls_manifest_response.json()
hlsManifestId=create_hls_manifest_response_json_data['data']['result']['id']
print('hlsManifest ID successfully created!!')

## Start Encoding

start_encoding_url = "https://api.bitmovin.com/v1/encoding/encodings/" +encodingId+ "/start"

start_encoding_payload = {
   "encodingMode":"THREE_PASS",
   "previewHlsManifests":[
      {
         "manifestId":hlsManifestId
      }
   ],
   "vodHlsManifests":[
      {
         "manifestId":hlsManifestId
      }
   ],
   "manifestGenerator":"V2"
}

start_encoding_headers = {
    "accept": "application/json",
    "content-type": "application/json",
    "X-Api-Key":bitmovin_api_key,
    "X-Tenant-Org-Id":bitmovin_tenant_id
}

start_encoding_response = requests.post(start_encoding_url, json=start_encoding_payload, headers=start_encoding_headers)

if start_encoding_response.status_code != 201:
    print("Encoding start failed with status code: ", start_encoding_response.status_code)
    print("Error response: ", start_encoding_response.json())
    exit()

print('Encoding started and moved to queue!!')
