from botocore.client import BaseClient
from botocore.exceptions import ClientError
from fastapi import APIRouter, Depends, File, HTTPException, Query, status, UploadFile
from fastapi.responses import JSONResponse, Response

from app.deps import s3_auth
from app.s3.upload import upload_file_to_bucket

router = APIRouter()


@router.post("/", status_code=status.HTTP_201_CREATED, summary="Upload files to AWS S3 Buckets",
             description="Upload a valid file to AWS S3 bucket", name="POST files to AWS S3",
             response_description="Successfully uploaded file to S3 bucket")
def upload_file(folder: str, s3: BaseClient = Depends(s3_auth), file_obj: UploadFile = File(...)):
    upload_obj = upload_file_to_bucket(s3_client=s3, file_obj=file_obj.file,
                                       bucket='testing-bucket-s3-uploader',
                                       folder=folder,
                                       object_name=file_obj.filename
                                       )

    if upload_obj:
        return JSONResponse(content="Object has been uploaded to bucket successfully",
                            status_code=status.HTTP_201_CREATED)
    else:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="File could not be uploaded")


@router.get("/", summary="Download a file from an AWS S3 Bucket",
            description="Download a file from an AWS S3 bucket", name="GET file from AWS S3",
            response_description="File contents")
def download_file(folder: str, object_name: str = Query(...),
                  s3: BaseClient = Depends(s3_auth)):
    try:
        response = s3.get_object(Bucket='testing-bucket-s3-uploader', Key=f"{folder}/{object_name}")
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code')
        if error_code in ('404', 'NoSuchKey'):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail="File could not be found in bucket")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="File could not be downloaded")

    return Response(content=response['Body'].read(), media_type='application/octet-stream')


@router.delete("/", summary="Delete a file from an AWS S3 Bucket",
               description="Delete a file from an AWS S3 bucket", name="DELETE file from AWS S3",
               response_description="File deleted from S3 bucket")
def delete_file(folder: str, object_name: str = Query(...),
                s3: BaseClient = Depends(s3_auth)):
    try:
        s3.delete_object(Bucket='testing-bucket-s3-uploader', Key=f"{folder}/{object_name}")
    except ClientError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="File could not be deleted")

    return JSONResponse(content="Object has been deleted from bucket successfully",
                        status_code=status.HTTP_200_OK)
